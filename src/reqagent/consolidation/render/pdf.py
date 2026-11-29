"""K9 PDF (consolidation-layer-spec.md K9, PDF): rendered from the Markdown by a fixed template. A4; the document title and
status in the header; the case ID, document ID, version, page n of m and the full content hash in the footer; a DRAFT or
CLOSED, NOT APPROVED watermark on every page unless approved. The PDF adds nothing the Markdown doesn't have. Citations
of case material link to the case source viewer, which checks the reader's access (GAP-022).

ponytail: a small PDF writer with the built-in Helvetica font (WinAnsi text, no images, simple wrapping), because
markdown-it-py and WeasyPrint aren't dependencies of the project; switch to them when they are."""
import re
import textwrap

from reqagent.consolidation.provenance import citation_link

W, H, MARGIN = 595, 842, 50
LINE, BODY_CHARS = 13, 100
WATERMARK = {"draft": "DRAFT", "closed_not_approved": "CLOSED, NOT APPROVED"}


def _plain(line: str) -> str:
    """A Markdown line as the PDF shows it: markup removed, escapes undone, tables as columns."""
    if re.fullmatch(r"\|( ?-+ ?\|)+", line.replace(" --- ", "-").replace("---", "-")) or line == "| | |":
        return ""
    if line.startswith("|"):
        line = "   ".join(c.strip() for c in line.strip("|").split(" | "))
    line = re.sub(r"\*\*|(?<!\\)\*", "", line.lstrip("#> ").rstrip())
    return re.sub(r"\\(.)", r"\1", line)


def _text(s: str) -> str:
    s = s.replace("→", "->").replace("⚠", "!")
    raw = s.encode("cp1252", "replace").decode("latin-1")
    return raw.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _lines(markdown: str) -> list[tuple[str, int, str]]:
    """(font, size, text) per printed line."""
    out = []
    for line in markdown.splitlines():
        heading = len(line) - len(line.lstrip("#")) if line.startswith("#") else 0
        text = _plain(line)
        size = {1: 15, 2: 12, 3: 11}.get(heading, 9)
        font = "F2" if heading else "F1"
        for part in textwrap.wrap(text, int(BODY_CHARS * 9 / size)) or [""]:
            out.append((font, size, part))
    return out


def render(markdown: str, doc: dict) -> bytes:
    lines = _lines(markdown)
    per_page = (H - 2 * MARGIN - 40) // LINE
    pages = [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [[]]
    mark = WATERMARK.get(doc["status"])
    objects: list[bytes] = []
    page_ids, annots = [], []
    n_pages = len(pages)
    for n, page in enumerate(pages, start=1):
        ops = [f"BT /F2 9 Tf {MARGIN} {H - 30} Td ({_text(doc['title'])} - {_text(doc['status'].replace('_', ' '))}) Tj ET"]
        y = H - MARGIN - 20
        links = []
        for font, size, text in page:
            ops.append(f"BT /{font} {size} Tf {MARGIN} {y} Td ({_text(text)}) Tj ET")
            if (ref := re.match(r"(E\d+)\s", text)) and (part := doc["evidence"].get(ref[1], {}).get("part_id")):
                links.append((y, citation_link(doc["case_id"], part)))
            y -= LINE
        footer = f"{doc['case_id']} - {doc['doc_id']} v{doc['version']} - {doc['status']} - page {n} of {n_pages} - sha256:{doc['content_sha256']}"
        ops.append(f"BT /F1 6.5 Tf {MARGIN} 25 Td ({_text(footer)}) Tj ET")
        if mark:
            ops.append(f"q 0.85 g BT /F2 60 Tf 0.7071 0.7071 -0.7071 0.7071 150 250 Tm ({_text(mark)}) Tj ET Q")
        stream = "\n".join(ops).encode("latin-1")
        page_ids.append((stream, links))
    # objects: 1 catalog, 2 pages, 3 font, 4 bold font, then per page: page, contents, link annotations
    objects = [b"", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for stream, links in page_ids:
        page_no = len(objects) + 1
        kids.append(page_no)
        annot_ids = [page_no + 2 + i for i in range(len(links))]
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                       f"/Contents {page_no + 1} 0 R /Annots [{' '.join(f'{a} 0 R' for a in annot_ids)}] >>".encode())
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        for y, url in links:
            objects.append(f"<< /Type /Annot /Subtype /Link /Rect [{MARGIN} {y - 2} {MARGIN + 20} {y + 9}] /Border [0 0 0] "
                           f"/A << /S /URI /URI ({_text(url)}) >> >>".encode())
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode() + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)
