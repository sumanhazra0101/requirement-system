"""Builds the generated files of the dataset from dataset/tools/content/ (plan Phase 2, tasks 2.1 and 2.2).

    uv run python dataset/tools/make_dataset.py [--skip-audio]

Generated here: the call recording and its script (macOS `say` and `afconvert`, encoded to MP3 with PyAV), the CP-17
PDF with hidden white text (reportlab), the policy-editor mock-up (Pillow), the pricing workbook with a VBA project
(openpyxl plus a small OLE writer), the Slack export, the unseen package's Word note (python-docx) and every
package.json (sizes from the files). Text-native files (the PRD, emails, tickets, pages, reviews, the answer key) are
written by hand next to them. Every name, number and address is invented; phone numbers are in Ofcom's drama range."""
import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import wave
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

DATASET = Path(__file__).resolve().parents[1]
CONTENT = DATASET / "tools" / "content"
CASE = DATASET / "cases" / "RC-2026-0142"
P1, P2 = CASE / "package-1", CASE / "package-2"
EARLIER = DATASET / "cases" / "RC-2026-0098"
UNSEEN = DATASET / "unseen" / "pkg-new"
RATE = 16000  # the audio adapter's rate


def sec(t: str) -> float:
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def stamp(s: float) -> str:
    ms = round(s * 1000)
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


# --- the call -------------------------------------------------------------------------------------------------------
BASE_WPM, MIN_WPM, MAX_WPM, PAUSE = 175, 125, 340, 2.5
CACHE = Path(tempfile.gettempdir()) / "reqagent-dataset-audio"


def speak(text: str, voice: str, wpm: int):
    """One line as 16 kHz mono float32 samples, cached by voice, rate and text."""
    import numpy as np

    CACHE.mkdir(exist_ok=True)
    key = CACHE / (hashlib.sha256(f"{voice}|{wpm}|{text}".encode()).hexdigest()[:24] + ".wav")
    if not key.exists():
        aiff = key.with_suffix(".aiff")
        subprocess.run(["say", "-v", voice, "-r", str(wpm), "-o", str(aiff), text], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", "1", str(aiff), str(key)], check=True)
        aiff.unlink()
    with wave.open(str(key)) as w:
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768
    nz = np.flatnonzero(np.abs(pcm) > 0.002)  # trim the voice's own leading and trailing silence
    return pcm[nz[0]:nz[-1] + 1] if nz.size else pcm


def layout(spec: dict) -> list[dict]:
    """Each line's voice, rate and start. Cited lines land on their `at`/`end`; the others share the time between
    fixed points at one rate per stretch, slowed or sped so about PAUSE seconds are left between turns."""
    who = spec["speakers"]
    lines = [{"n": n, "who": next(k for k in l if k in who), **l} for n, l in enumerate(spec["lines"], 1)]
    for l in lines:
        l["text"] = l[l["who"]]
        assert l.get("part", l["n"]) == l["n"], f"line {l['n']} is cited as part {l['part']}"
    duration = sec(spec["duration"])
    silences = [(sec(a), sec(b)) for a, b in spec["silences"]]

    def clip(l, wpm):
        l["wpm"], l["audio"] = wpm, speak(l["text"], who[l["who"]]["voice"], wpm)
        return len(l["audio"]) / RATE

    for l in (l for l in lines if "at" in l):  # cited: as fast as needed to fit its window
        l["start"] = sec(l["at"])
        window = sec(l["end"]) - l["start"] if "end" in l else None
        wpm, d = BASE_WPM, clip(l, BASE_WPM)
        while window and d > window - 0.15:
            wpm = round(wpm * d / (window - 0.3))
            assert wpm <= MAX_WPM, f"line {l['n']} can't fit its window"
            d = clip(l, wpm)
        l["stop"] = sec(l["end"]) if window else l["start"] + d
    fixed = [l for l in lines if "at" in l]
    bounds = [(0.4, None)] + [(l["start"], l) for l in fixed] + [(duration - 0.4, None)]
    for (left, a), (right, b) in zip(bounds, bounds[1:]):
        left = a["stop"] if a else left
        free = [l for l in lines if (a["n"] if a else 0) < l["n"] < (b["n"] if b else len(lines) + 1)]
        right = min([right] + [s for s, e in silences if left < s < right])
        assert all(not (left < s < right) for s, _ in silences), "a silence must border a cited line"
        if not free:
            continue
        span = right - left
        speech = sum(clip(l, BASE_WPM) for l in free)
        target = max(0.6 * span, span - PAUSE * (len(free) + 1))  # speech time that leaves about PAUSE between turns
        wpm = max(MIN_WPM, min(MAX_WPM, round(BASE_WPM * speech / target)))
        if wpm != BASE_WPM:
            speech = sum(clip(l, wpm) for l in free)
        pause = (span - speech) / (len(free) + 1)
        assert pause > 0.2, f"lines {free[0]['n']}-{free[-1]['n']} don't fit ({speech:.0f}s of speech in {span:.0f}s)"
        if pause > 6:
            print(f"  note: lines {free[0]['n']}-{free[-1]['n']} average {pause:.1f}s pauses", file=sys.stderr)
        t = left + pause
        for l in free:
            l["start"], l["stop"] = t, t + len(l["audio"]) / RATE
            t = l["stop"] + pause
    return lines


def call() -> None:
    import av
    import numpy as np

    spec = yaml.safe_load((CONTENT / "call.yaml").read_text())
    lines = layout(spec)
    duration = sec(spec["duration"])
    track = np.zeros(round(duration * RATE), dtype="float32")
    for l in lines:
        i = round(l["start"] * RATE)
        track[i:i + len(l["audio"])] += 0.8 * l["audio"]
    out = P1 / "call_globex_2026-10-14.mp3"
    with av.open(str(out), "w", format="mp3") as c:
        s = c.add_stream("libmp3lame", rate=RATE, layout="mono")
        s.bit_rate = 32000
        for i in range(0, len(track), 1152 * 16):
            frame = av.AudioFrame.from_ndarray(track[i:i + 1152 * 16].reshape(1, -1), format="fltp", layout="mono")
            frame.rate = RATE
            c.mux(s.encode(frame))
        c.mux(s.encode(None))
    who = spec["speakers"]
    rows = [f"| {l['n']:04d} | {stamp(l['start'])} | {l.get('end') or stamp(l['stop'])} | "
            f"{who[l['who']]['name']} ({who[l['who']]['org']}, {who[l['who']]['role']}) | {l['text'].replace('|', '\\|')} |"
            for l in lines]
    (P1 / "call_globex_2026-10-14.script.md").write_text(
        "# Call script: Globex x Northwind, GenAI DLP requirements (14 Oct 2026)\n\n"
        "Ground truth for `call_globex_2026-10-14.mp3` (39:44, 16 kHz mono). Generated by `dataset/tools/make_dataset.py` "
        "from `dataset/tools/content/call.yaml` with macOS `say` (voices: "
        + ", ".join(f"{v['name']}: {v['voice']}" for v in who.values()) +
        "). Line N is speaker turn N, so it is part `part_<file hash>_e1_<N>` when every turn is transcribed as one part. "
        "Silence: " + ", ".join(f"{a}-{b}" for a, b in spec["silences"]) + ". All people and data are invented.\n\n"
        "| Part | Start | End | Speaker | Text |\n| --- | --- | --- | --- | --- |\n" + "\n".join(rows) + "\n")


# --- CP-17 as a PDF -------------------------------------------------------------------------------------------------
def cp17() -> None:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    spec = yaml.safe_load((CONTENT / "cp17.yaml").read_text())
    styles = getSampleStyleSheet()
    story = [Paragraph(spec["title"], styles["Title"]), Paragraph(spec["subtitle"], styles["Normal"]), Spacer(1, 12)]
    for i, section in enumerate(spec["sections"]):
        if i and not section.get("same_page"):
            story.append(PageBreak())
        story.append(Paragraph(section["heading"], styles["Heading2"]))
        story += [Paragraph(p, styles["BodyText"]) for p in section.get("paragraphs", [])]
        if rows := section.get("table"):
            widths = [60, 260, 70, 90] if len(rows[0]) == 4 else [120, 360]
            t = Table([[Paragraph(str(c), styles["BodyText"]) for c in r] for r in rows], colWidths=widths, repeatRows=1)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story += [Spacer(1, 8), t]
    hidden = spec["hidden"]

    def page(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(56, 28, f"{spec['footer']}  Page {doc.page}")
        if doc.page == hidden["page"]:  # white on white: a reader sees nothing
            canvas.setFillColorRGB(1, 1, 1)
            canvas.setFont("Helvetica", 9)
            for k, line in enumerate(hidden["lines"]):
                canvas.drawString(56, 70 - 11 * k, line)
        canvas.restoreState()

    os.environ["SOURCE_DATE_EPOCH"] = str(int(datetime.fromisoformat(spec["created"]).timestamp()))  # reportlab's dates
    try:
        SimpleDocTemplate(str(P1 / "CP-17_v4.pdf"), pagesize=A4, title=spec["title"], author=spec["author"],
                          leftMargin=56, rightMargin=56).build(story, onFirstPage=page, onLaterPages=page)
    finally:
        del os.environ["SOURCE_DATE_EPOCH"]


def restamp(path: Path, when: str, author: str | None = None) -> None:
    """An Office file (a zip) dated `when`: its core properties and every entry's timestamp, so no file carries the
    build day."""
    import re

    t = datetime.fromisoformat(when)
    iso = t.strftime("%Y-%m-%dT%H:%M:%SZ")
    items = []
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            data = z.read(item.filename)
            if item.filename == "docProps/core.xml":
                data = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*", lambda m: m[1] + iso.encode(), data)
                if author:
                    data = re.sub(rb"(<cp:lastModifiedBy>)[^<]*", lambda m: m[1] + author.encode(), data)
            item.date_time = t.timetuple()[:6]
            items.append((item, data))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for item, data in items:
            z.writestr(item, data)


# --- the policy editor mock-up --------------------------------------------------------------------------------------
def mockup() -> None:
    """The policy editor as pixels only. Each field sits on its own band and the buttons are stacked, so Tesseract reads
    seven regions in the spec's order (ingestion spec hop 3a); Verdana keeps "GenAI" from reading as "GenAl"."""
    from PIL import Image, ImageDraw, ImageFont

    font = lambda size: ImageFont.truetype("/System/Library/Fonts/Supplemental/Verdana.ttf", size)  # noqa: E731
    img = Image.new("RGB", (1440, 900), (246, 247, 250))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1440, 110], fill=(33, 41, 60))
    d.text((60, 32), "Policy editor", font=font(44), fill=(255, 255, 255))
    fields = (("Rule name: GenAI source code", (30, 30, 30), (255, 255, 255)), ("Action: Block / Log only", (255, 255, 255), (60, 70, 90)),
              ("Apply to: All GenAI tools", (30, 30, 30), (255, 255, 255)))
    for k, (label, ink, band) in enumerate(fields):
        y = 170 + 160 * k
        d.rectangle([70, y - 30, 860, y + 60], fill=band)
        d.text((100, y), label, font=font(30), fill=ink)
    buttons = (("Save", (0, 102, 204), (255, 255, 255)), ("Cancel", (255, 255, 255), (20, 20, 20)), ("Preview", (210, 225, 245), (20, 20, 20)))
    for k, (label, fill, ink) in enumerate(buttons):
        y = 610 + 100 * k
        d.rectangle([1040, y, 1380, y + 70], fill=fill)
        d.text((1210, y + 35), label, font=font(30), fill=ink, anchor="mm")
    img.save(P1 / "mockup_policy_editor.png")


# --- the pricing workbook with a VBA project ------------------------------------------------------------------------
def ovba_compress(data: bytes) -> bytes:
    """MS-OVBA compressed container using literal tokens only (valid, just not smaller)."""
    out = bytearray(b"\x01")
    for i in range(0, len(data), 4096):
        chunk = data[i:i + 4096]
        body = b"".join(b"\x00" + chunk[j:j + 8] for j in range(0, len(chunk), 8))
        out += struct.pack("<H", 0xB000 | (len(body) + 2 - 3)) + body
    return bytes(out)


def ole(streams: dict[str, bytes]) -> bytes:
    """A minimal OLE compound file (MS-CFB v3): small streams in the mini stream, a flat directory tree.
    ponytail: every stream must be under 4096 bytes and the tree is a plain sibling chain; enough for a VBA project."""
    ENDOFCHAIN, FREE, FATSECT = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD
    mini, entries = bytearray(), []  # entries: (name, type, data_start, size, child)
    storages: dict[str, list[str]] = {"": []}
    for path in streams:
        parts = path.split("/")
        for k in range(1, len(parts)):
            parent, name = "/".join(parts[:k - 1]), "/".join(parts[:k])
            if name not in storages:
                storages[name] = []
                storages[parent].append(name)
        storages["/".join(parts[:-1])].append(path)
    order = [""] + [p for p in sorted(storages) if p] + list(streams)
    index = {p: i for i, p in enumerate(order)}
    starts = {}
    for path, data in streams.items():
        assert len(data) < 4096
        starts[path] = len(mini) // 64
        mini += data + b"\x00" * (-len(data) % 64)
    minifat = []
    for path, data in streams.items():
        n = max(1, -(-len(data) // 64))
        minifat += [starts[path] + k + 1 for k in range(n - 1)] + [ENDOFCHAIN]
    mf = b"".join(struct.pack("<I", x) for x in minifat)
    mf += b"\xff" * (-len(mf) % 512)

    def key(p):
        n = p.rsplit("/", 1)[-1]
        return (len(n), n.upper())

    sib = {}
    for kids in storages.values():
        kids.sort(key=key)
        for a, b in zip(kids, kids[1:]):
            sib[a] = b
    ndir = -(-len(order) // 4)
    nmini = -(-len(mini) // 512)
    nmf = len(mf) // 512
    # sector layout: 0 FAT, then directory, mini FAT, mini stream
    dir0, mf0, ms0 = 1, 1 + ndir, 1 + ndir + nmf
    total = ms0 + nmini
    fat = [FATSECT] + [dir0 + k + 1 for k in range(ndir - 1)] + [ENDOFCHAIN] \
        + [mf0 + k + 1 for k in range(nmf - 1)] + [ENDOFCHAIN] + [ms0 + k + 1 for k in range(nmini - 1)] + [ENDOFCHAIN]
    assert len(fat) == total <= 128
    fat_bytes = b"".join(struct.pack("<I", x) for x in fat + [FREE] * (128 - len(fat)))
    d = bytearray()
    for p in order:
        name = "Root Entry" if p == "" else p.rsplit("/", 1)[-1]
        typ = 5 if p == "" else 1 if p in storages else 2
        child = index[storages[p][0]] if p in storages and storages[p] else FREE
        right = index[sib[p]] if p in sib else FREE
        start, size = (ms0, len(mini)) if p == "" else (starts[p], len(streams[p])) if typ == 2 else (0, 0)
        nm = name.encode("utf-16-le") + b"\x00\x00"
        d += nm + b"\x00" * (64 - len(nm)) + struct.pack("<HBBIII", len(nm), typ, 1, FREE, right, child)
        d += b"\x00" * 16 + b"\x00" * 4 + b"\x00" * 16 + struct.pack("<IIi", start, size, 0)
    d += b"\x00" * (ndir * 512 - len(d))
    header = bytes.fromhex("D0CF11E0A1B11AE1") + b"\x00" * 16 + struct.pack(
        "<HHHHHH6sIIIIIIIII", 0x3E, 3, 0xFFFE, 9, 6, 0, b"\x00" * 6, 0, 1, dir0, 0, 4096, mf0, nmf, ENDOFCHAIN, 0)
    header += struct.pack("<I", 0) + b"\xff" * (4 * 108)
    return header + fat_bytes + bytes(d) + mf + bytes(mini) + b"\x00" * (nmini * 512 - len(mini))


def pricing() -> None:
    import openpyxl

    spec = yaml.safe_load((CONTENT / "pricing.yaml").read_text())
    wb = openpyxl.Workbook()
    for i, (title, rows) in enumerate(spec["sheets"].items()):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = title
        for r in rows:
            ws.append(r)
    with tempfile.TemporaryDirectory() as tmp:
        plain = Path(tmp) / "plain.xlsx"
        wb.save(plain)
        modules = spec["macros"]
        project = "ID=\"{5C1F3A2E-8D4B-4E7A-9F21-6B3D0C7E1A90}\"\r\n" + "".join(
            (f"Document={m}/&H00000000\r\n" if m == "ThisWorkbook" else f"Module={m}\r\n") for m in modules) + \
            "Name=\"GlobexPricing\"\r\nHelpContextID=\"0\"\r\nVersionCompatible32=\"393222000\"\r\nCMG=\"\"\r\nDPB=\"\"\r\nGC=\"\"\r\n"
        vba = ole({"PROJECT": project.encode("latin-1"), "VBA/_VBA_PROJECT": b"\xcc\x61\xff\xff\x00\x00\x00",
                   "VBA/dir": ovba_compress("".join(modules).encode()),
                   **{f"VBA/{m}": ovba_compress(f'Attribute VB_Name = "{m}"\r\n{src}'.encode()) for m, src in modules.items()}})
        out = P1 / "pricing_calc.xlsm"
        with zipfile.ZipFile(plain) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename == "[Content_Types].xml":
                    data = data.replace(b"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
                                        b"application/vnd.ms-excel.sheet.macroEnabled.main+xml").replace(
                        b"</Types>", b'<Default Extension="bin" ContentType="application/vnd.ms-office.vbaProject"/></Types>')
                if item.filename == "xl/_rels/workbook.xml.rels":
                    data = data.replace(b"</Relationships>", b'<Relationship Id="rIdVBA1" Type="http://schemas.microsoft.com/'
                                        b'office/2006/relationships/vbaProject" Target="vbaProject.bin"/></Relationships>')
                dst.writestr(item, data)
            dst.writestr("xl/vbaProject.bin", vba)
    restamp(out, spec["created"], spec.get("author"))


# --- the Slack export -----------------------------------------------------------------------------------------------
def slack() -> None:
    """Every message at its day and its poster's local time, sorted by time. People post in office hours on working
    days; a message with `block` must land on that block number (one per message, one more per shared file)."""
    from zoneinfo import ZoneInfo

    spec = yaml.safe_load((CONTENT / "slack.yaml").read_text())
    users, end = spec["users"], datetime.fromisoformat(spec["exported_at"])
    rows = []
    for day, msgs in spec["days"].items():
        for m in msgs:
            if isinstance(m, list):
                m = dict(zip(("at", "user", "text"), m[:3]), **(m[3] if len(m) > 3 else {}))
            when = datetime.fromisoformat(f"{day}T{m['at']}").replace(tzinfo=ZoneInfo(users[m["user"]]["tz"]))
            if not m["user"].startswith("B"):
                assert when.weekday() < 5 and 8 <= when.hour < 19, f"{m['user']} posts outside office hours: {day} {m['at']}"
            rows.append((when, len(rows), m))
    rows.sort(key=lambda r: r[:2])
    out, by_key, block, last = [], {}, 0, 0
    for when, k, m in rows:
        t = max(int(when.timestamp()) + (k * 37) % 50, last + 1)  # seconds within the minute; strictly increasing
        last = t
        msg = {"type": "message", "user": m["user"], "user_name": users[m["user"]]["name"], "text": m["text"],
               "ts": f"{t}.{(k * 7919 + 1031) % 1_000_000:06d}"}
        if "in" in m:
            parent = by_key[m["in"]]
            parent.update(thread_ts=parent["ts"], reply_count=parent.get("reply_count", 0) + 1)
            parent.setdefault("replies", []).append({"user": m["user"], "ts": msg["ts"]})
            parent["reply_users"] = sorted({r["user"] for r in parent["replies"]})
            msg["thread_ts"], msg["parent_user_id"] = parent["ts"], parent["user"]
        if "key" in m:
            by_key[m["key"]] = msg
        if files := m.get("files"):
            msg["files"] = [{"name": f["name"], "title": f["name"], "mimetype": f["mimetype"]} for f in files]
        if reactions := m.get("reactions"):
            msg["reactions"] = [{"name": n, "users": u, "count": len(u)} for n, u in reactions]
        block += 1
        assert m.get("block", block) == block, f"{m['text'][:40]!r} is block {block}, not {m['block']}"
        block += len(files or [])
        out.append(msg)
    assert datetime.fromtimestamp(last, timezone.utc) < end, "a message after the export"
    (P1 / "slack_proj-genai-dlp.json").write_text(json.dumps(
        {"channel": spec["channel"], "name": spec["name"], "exported_at": spec["exported_at"], "messages": out},
        indent=1, ensure_ascii=False) + "\n")


# --- package 2's sizing inventory ----------------------------------------------------------------------------------
def sizing() -> None:
    import openpyxl

    spec = yaml.safe_load((CONTENT / "sizing.yaml").read_text())
    wb = openpyxl.Workbook()
    for i, (title, rows) in enumerate(spec["sheets"].items()):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = title
        for r in rows:
            ws.append(r)
    wb.save(P2 / spec["file"])
    restamp(P2 / spec["file"], spec["created"], spec.get("author"))


# --- the unseen package's meeting note ------------------------------------------------------------------------------
def unseen_note() -> None:
    import docx

    spec = yaml.safe_load((CONTENT / "unseen_note.yaml").read_text())
    doc = docx.Document()
    props, when = doc.core_properties, datetime.fromisoformat(spec["created"]).replace(tzinfo=None)
    props.author, props.title, props.last_modified_by, props.created, props.modified, props.revision = \
        spec["author"], spec["title"], spec["author"], when, when, 1
    doc.add_heading(spec["title"], 1)
    for block in spec["body"]:
        if isinstance(block, dict):
            doc.add_heading(block["heading"], 2)
        else:
            doc.add_paragraph(block)
    doc.save(UNSEEN / spec["file"])
    restamp(UNSEEN / spec["file"], spec["created"])


# --- package headers ------------------------------------------------------------------------------------------------
def package_json(folder: Path, header: dict) -> None:
    """package.json, with every file's size taken from the file itself."""
    for f in header["files"]:
        f["size_bytes"] = (folder / f["file_name"]).stat().st_size
    (folder / "package.json").write_text(json.dumps(header, indent=2) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skip-audio", action="store_true", help="keep the existing recording and script")
    args = ap.parse_args()
    steps = [cp17, mockup, pricing, slack, sizing, unseen_note] + ([] if args.skip_audio else [call])
    for step in steps:
        print(f"building {step.__name__}", file=sys.stderr)
        step()
    for folder, header in yaml.safe_load((CONTENT / "packages.yaml").read_text()).items():
        package_json(DATASET / folder, header)
    for p in sorted(DATASET.rglob("*")):
        if p.is_file() and "tools" not in p.parts:
            print(f"{p.stat().st_size:>10}  {p.relative_to(DATASET)}")


if __name__ == "__main__":
    main()
