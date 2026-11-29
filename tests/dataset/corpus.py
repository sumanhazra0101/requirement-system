"""Text of every dataset file, and the quotes the layer specs cite, for the dataset tests."""
import json
import re
from email import policy
from email.parser import BytesParser
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "dataset"
CASE = DATASET / "cases" / "RC-2026-0142"
P1 = CASE / "package-1"
P2 = CASE / "package-2"
CALL = P1 / "call_globex_2026-10-14.mp3"
SCRIPT = P1 / "call_globex_2026-10-14.script.md"
SPECS = ["architecture-overview.md", "ingestion-layer-spec.md", "context-layer-spec.md", "multi-agent-layer-spec.md",
         "consolidation-layer-spec.md"]
SKIP = {"tools", "research", "answer_key", "README.md"}  # not input: generator content, research notes, the key, the readme


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _strings(v) -> list[str]:
    if isinstance(v, str):
        return [v]
    if isinstance(v, dict):
        return [s for x in v.values() for s in _strings(x)]
    if isinstance(v, list):
        return [s for x in v for s in _strings(x)]
    return []


@cache
def text_of(path: Path) -> str:
    """What a reader (or OCR) finds in the file, whitespace collapsed. Audio is read from its script."""
    suffix = path.suffix.lower()
    if suffix == ".json":
        return norm("\n".join(_strings(json.loads(path.read_text()))))
    if suffix == ".eml":
        msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        return norm(" ".join([str(msg.get(h, "")) for h in ("From", "To", "Cc", "Subject")]
                             + [p.get_content() for p in msg.walk() if p.get_content_maintype() == "text"]))
    if suffix == ".pdf":
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return norm("\n".join(p.extract_text() or "" for p in pdf.pages))
    if suffix == ".png":  # what the Image adapter's OCR reads, regions joined with " | "
        from PIL import Image
        from reqagent.ingestion.adapters.image import ocr
        return norm(ocr(Image.open(path))[0])
    if suffix == ".docx":
        import docx
        return norm("\n".join(p.text for p in docx.Document(path).paragraphs))
    if suffix in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(path, keep_vba=True)
        return norm(" ".join(str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value is not None))
    if suffix in (".mp3", ".wav", ".bin"):
        return ""
    return norm(path.read_text())


def dataset_files() -> list[Path]:
    return sorted(p for p in DATASET.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(DATASET).parts)
                  and p.name != ".DS_Store")


@cache
def corpus() -> dict[str, str]:
    """Every dataset file's text, plus the policy registry (the specs quote policies too)."""
    out = {str(p.relative_to(ROOT)): text_of(p) for p in dataset_files()}
    out |= {str(p.relative_to(ROOT)): norm(p.read_text()) for p in sorted((ROOT / "policies").glob("*.yaml"))}
    return out


def found_in(quote: str) -> list[str]:
    q = norm(quote)
    return [name for name, text in corpus().items() if q in text]


# --- the script's timing table --------------------------------------------------------------------------------------
ROW = re.compile(r"^\|\s*(\d{4})\s*\|\s*(\d{2}:\d{2}:\d{2}\.\d{3})\s*\|\s*(\d{2}:\d{2}:\d{2}\.\d{3})\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|$")


def script_rows() -> dict[int, dict]:
    rows = {}
    for line in SCRIPT.read_text().splitlines():
        if m := ROW.match(line):
            rows[int(m[1])] = {"start": m[2], "end": m[3], "speaker": m[4], "text": m[5].replace("\\|", "|")}
    return rows


def seconds(t: str) -> float:
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# --- quotes the specs cite --------------------------------------------------------------------------------------------
# Strings the specs put in quote fields that are not words from any source: placeholders, verdict codes and the
# search-record summary the Precedent Agent writes itself. Everything else must be in the dataset.
# The guardrail owner's comment belongs to a hold the dataset doesn't script (consolidation spec §5, FR-11).
# Names the dataset changed on purpose (dataset/README.md, "Known differences from the specs"): a spec quote is looked
# for with the dataset's name.
RENAMED = {"Copilot Workspace": "Codeloom Workspace"}
NOT_SOURCE_TEXT = {"string", "", "no_record", "No earlier decision found.", "Use the person's token, not the address."}
ID_KEYS = {"part_id", "block_no", "block_id", "doc_id"}


def _walk(v, out: set[str]):
    if isinstance(v, dict):
        if ID_KEYS & v.keys() and "source_id" not in v and isinstance(v.get("text"), str):  # not a drafted sentence
            out.add(v["text"])
        for k, x in v.items():
            if k in ("quote", "snippet", "comment") and isinstance(x, str):
                out.add(x)
            else:
                _walk(x, out)
    elif isinstance(v, list):
        for x in v:
            _walk(x, out)


def spec_quotes() -> dict[str, set[str]]:
    """quote -> the specs citing it: every `quote` and `snippet`, the `text` of every record with an ID (parts, blocks,
    index records) and the body of every <part> tag. Tokenised and quarantine-stub texts are ingestion outputs, not
    source text. A trailing ellipsis marks a cut snippet."""
    out: dict[str, set[str]] = {}
    for name in SPECS:
        doc = (ROOT / "docs" / name).read_text()
        found: set[str] = set(re.findall(r'"(?:quote|snippet|comment)": "((?:[^"\\]|\\.)*)"', doc))
        for block in re.findall(r"```json\n(.*?)```", doc, re.S):
            try:
                _walk(json.loads(block), found)
            except json.JSONDecodeError:
                pass
        found = {json.loads(f'"{q}"') if "\\" in q else q for q in found}
        for body in re.findall(r'<part id=\\"[^>]*?>\\n(.*?)\\n</part>', doc):
            found.add(json.loads(f'"{body}"'))
        for q in found:
            q = q.rstrip("…").strip().removeprefix("OCR: ")
            for was, now in RENAMED.items():
                q = q.replace(was, now)
            if q in NOT_SOURCE_TEXT or "<EMAIL:" in q or "<PERSON:" in q or q.startswith("[quarantined"):
                continue
            out.setdefault(q, set()).add(name)
    return out
