"""PDF adapter (ingestion-layer-spec.md §3, §5, §8.3), with pdfplumber. Rejects JavaScript and launch actions. Text that
a reader cannot see (white, tiny or off the page) becomes a `hidden` block; tables become `table` blocks; annotations
and filled-in form fields become `metadata` blocks; a page without a text layer is read by OCR. Attached files go back to the Gateway."""
import io

import pdfplumber
from pdfminer.pdftypes import PDFStream, resolve1
from pdfminer.psparser import PSLiteral
from pdfminer.utils import decode_text

from reqagent.ingestion.adapters import md_table, reject
from reqagent.ingestion.adapters.image import OCR_MODEL, ocr
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, DocLocator

VERSION = "1.0.0"
NAME = f"pdf@{VERSION}"


def _name(v):
    return v.name if isinstance(v, PSLiteral) else v


def _active(v, depth=0) -> str | None:
    """JavaScript or a launch action anywhere inside a PDF object."""
    if depth > 20:
        return None
    if isinstance(v, PDFStream):
        v = v.attrs
    if isinstance(v, dict):
        if "JS" in v or "JavaScript" in v or _name(v.get("S")) == "JavaScript":
            return "JavaScript found"
        if _name(v.get("S")) == "Launch":
            return "launch action found"
        return next((r for x in v.values() if (r := _active(x, depth + 1))), None)
    if isinstance(v, list):
        return next((r for x in v if (r := _active(x, depth + 1))), None)
    return None


def _scan(doc) -> tuple[str | None, list[tuple[str, bytes]]]:
    """Every object in the file, including those inside object streams: active content, and attached files."""
    files = []
    for xref in doc.xrefs:
        for objid in xref.get_objids():
            try:
                obj = doc.getobj(objid)
            except Exception:  # noqa: BLE001 - a broken object is skipped; pages are parsed separately
                continue
            if why := _active(obj):
                return why, []
            if isinstance(obj, dict) and "EF" in obj:
                ef = resolve1(obj["EF"])
                stream = resolve1(ef.get("F") or ef.get("UF"))
                name = resolve1(obj.get("UF") or obj.get("F") or b"attachment")
                files.append((name.decode("utf-8", "replace") if isinstance(name, bytes) else str(name), stream.get_data()))
    return None, files


def _hidden(c, page) -> bool:
    """White or near-white fill, a size under 1 pt, or outside the page: text a reader does not see."""
    if c.get("size", 12) < 1 or c["x1"] < 0 or c["x0"] > page.width or c["bottom"] < 0 or c["top"] > page.height:
        return True
    col = c.get("non_stroking_color")
    if col is None:
        return False
    col = tuple(col) if isinstance(col, (list, tuple)) else (col,)
    if not all(isinstance(x, (int, float)) for x in col):
        return False
    return (len(col) in (1, 3) and all(x >= 0.98 for x in col)) or (len(col) == 4 and all(x <= 0.02 for x in col))


def _text(v) -> str:
    v = resolve1(v)
    return decode_text(v) if isinstance(v, bytes) else _name(v) if isinstance(v, PSLiteral) else str(v)


def _form_fields(page) -> list[str]:
    """Filled-in form fields on the page (widget annotations), as `Form field <name>: <value>`."""
    # ponytail: fields without a widget on any page are not read; walk /AcroForm /Fields if such files turn up
    out = []
    for a in page.annots:
        d = a.get("data") or {}
        if _name(resolve1(d.get("Subtype"))) != "Widget":
            continue
        parent = resolve1(d.get("Parent")) or {}
        name, value = d.get("T") or parent.get("T"), d.get("V") or parent.get("V")
        if value is not None and _text(value).strip():
            out.append(f"Form field {_text(name) if name is not None else '?'}: {_text(value).strip()}")
    return out


def run(data: bytes, item, settings) -> AdapterResult:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        why, attached = _scan(pdf.doc)
        if why:
            return reject(item, "unsafe_content", why, NAME)
        limit = settings["adapters"]["pdf"]["max_pages"]
        if len(pdf.pages) > limit:
            return reject(item, "too_large", f"{len(pdf.pages)} pages; the limit is {limit}", NAME)
        blocks, empty, checks, ocr_used = [], 0, ["hidden_text_by_colour_size_position"], False

        def add(kind, text, page, visibility="visible", region=None):
            lines = text.count("\n") + 1
            blocks.append(Block(block_no=len(blocks) + 1, kind=kind, text=text, visibility=visibility,
                                locator=DocLocator(page=page, line_start=1, line_end=lines, region=region)))

        for pno, page in enumerate(pdf.pages, 1):
            tables = page.find_tables()
            boxes = [t.bbox for t in tables]

            def in_table(o):
                return any(b[0] - 1 <= o["x0"] and o["x1"] <= b[2] + 1 and b[1] - 1 <= o["top"] and o["bottom"] <= b[3] + 1 for b in boxes)

            chars = [c for c in page.chars]
            visible = page.filter(lambda o: o.get("object_type") != "char" or not (_hidden(o, page) or in_table(o)))
            hidden = page.filter(lambda o: o.get("object_type") == "char" and _hidden(o, page))
            before = len(blocks)
            if text := (visible.extract_text() or "").strip():
                add("text", text, pno)
            for t in tables:
                rows = [[c or "" for c in r] for r in t.extract()]
                if rows:
                    x0, top, x1, bottom = t.bbox
                    add("table", md_table(rows), pno, region=[round(x0), round(top), round(x1 - x0), round(bottom - top)])
            if text := (hidden.extract_text() or "").strip():
                add("text", text, pno, "hidden")
            for a in page.annots:
                if note := (a.get("contents") or "").strip():
                    add("text", note, pno, "metadata")
            if fields := _form_fields(page):
                add("text", "\n".join(fields), pno, "metadata")
            if not chars:  # no text layer: a scanned page
                ocr_used = True
                text, _, _ = ocr(page.to_image(resolution=200).original)
                if text.strip():
                    add("text", text.strip(), pno)
            if len(blocks) == before:
                empty += 1
        if ocr_used:
            checks.append("ocr_of_pages_without_text")
        n = len(pdf.pages)
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="parser", model=OCR_MODEL if ocr_used else None,
                         quality={"pages": n, "empty_units": empty}, cross_checks=checks,
                         coverage=AdapterCoverage(unit="pages", expected=n, covered=n), blocks=blocks, embedded=attached)
