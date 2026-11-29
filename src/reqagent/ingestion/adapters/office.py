"""Office adapter: DOCX, XLSX, PPTX (ingestion-layer-spec.md §3, §5, §8.3). Before parsing it rejects macros (a VBA
project part), ActiveX controls, external links (a remote template, a linked object; hyperlinks are fine) and zip bombs;
macros are never run. Hidden text, white text, hidden sheets, rows and columns become `hidden` blocks; comments, speaker
notes, tracked changes and alt text become `metadata` blocks. Embedded files an adapter can read go back to the Gateway
as files of their own; any other embedded object becomes an `unparsed` block.

Coverage is counted from the file's own XML, not from what the parser returned: every paragraph of text in the
document, its headers, footers, notes, comments, shared strings and drawings is expected, and one whose text is in no
block is a gap named by its XML part. So text the parser misses makes coverage incomplete instead of vanishing."""
import io
import mimetypes
import posixpath
import re
import zipfile

from lxml import etree

from reqagent.ingestion.adapters import DOCM, DOCX, PPTM, PPTX, XLSM, XLSX, md_table, reject, zip_bomb
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, DocLocator, Gap, Media

VERSION = "1.0.0"
NAME = f"office@{VERSION}"
EMBEDDED = re.compile(r"^(word|xl|ppt)/(embeddings|media)/[^/]+$")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"  # a second copy of what Choice holds
TEXT_NODES = (f"{{{W}}}t", f"{{{A}}}t", f"{{{X}}}t", f"{{{P}}}text")
PARAGRAPHS = {f"{{{W}}}p", f"{{{A}}}p", f"{{{X}}}si", f"{{{X}}}is", f"{{{X}}}comment", f"{{{P}}}cm"}
TEXT_PARTS = re.compile(r"^(word/(document|header\d*|footer\d*|footnotes|endnotes|comments)|ppt/(slides/slide\d+|notesSlides/notesSlide\d+"
                        r"|comments/[^/]+)|xl/(sharedStrings|worksheets/sheet\d+|drawings/drawing\d+|comments\d*))\.xml$")
EXTERNAL = re.compile(rb"<Relationship\b[^>]*>")


def _unsafe(z: zipfile.ZipFile, item, settings) -> str | None:
    names = z.namelist()
    vba = [n for n in names if n.lower().endswith("vbaproject.bin")]
    if vba or item.detected_type in (XLSM, DOCM, PPTM):
        return f"VBA project found ({', '.join(vba) or 'macro-enabled format'}); macros are never run"
    if any("/activex/" in n.lower() for n in names):
        return "ActiveX controls found"
    if any(n.startswith("xl/externalLinks/") for n in names):
        return "external workbook links found"
    for n in names:
        if n.endswith(".rels"):
            for rel in EXTERNAL.findall(z.read(n)):
                kind, target = re.search(rb'Type="[^"]*/([^"/]+)"', rel), re.search(rb'Target="([^"]*)"', rel)
                if b'TargetMode="External"' in rel and kind and kind.group(1) != b"hyperlink":
                    return f"external link found ({kind.group(1).decode()} -> {target.group(1).decode(errors='replace')[:100] if target else '?'})"
    return zip_bomb(z, settings)


def _texts(root) -> list[list[str]]:
    """The text nodes of each paragraph under `root`, in order. A paragraph inside another (a text box) is its own."""
    paras: dict = {}
    for t in root.iter(*TEXT_NODES):
        ancestors = list(t.iterancestors())
        if any(a.tag == FALLBACK for a in ancestors):
            continue
        para = next((a for a in ancestors if a.tag in PARAGRAPHS), t)
        paras.setdefault(para, []).append(t.text or "")
    return list(paras.values())


def _squash(s: str) -> str:
    return re.sub(r"\s+|\\", "", s)


def _coverage(z: zipfile.ZipFile, blocks: list[Block]) -> tuple[int, int, list[Gap]]:
    """(expected, covered, gaps) in paragraphs of the file's own text, each found in some block or not."""
    found = _squash("\n".join(b.text or "" for b in blocks))
    expected = covered = 0
    gaps = []
    for name in sorted(n for n in z.namelist() if TEXT_PARTS.match(n)):
        missing = 0
        for nodes in _texts(etree.fromstring(z.read(name))):
            pieces = [_squash(n) for n in nodes if _squash(n)]
            if not pieces:
                continue
            expected += 1
            # ponytail: a substring check, so a short paragraph whose words occur elsewhere counts as found
            if all(p in found for p in pieces):
                covered += 1
            else:
                missing += 1
        if missing:
            gaps.append(Gap(from_=name, to=missing, reason="text_not_extracted"))
    return expected, covered, gaps


def run(data: bytes, item, settings) -> AdapterResult:
    from reqagent.ingestion import adapters
    from reqagent.ingestion.gateway import detect

    z = zipfile.ZipFile(io.BytesIO(data))
    if why := _unsafe(z, item, settings):
        return reject(item, "unsafe_content", why, NAME)
    blocks: list[Block] = []

    def add(kind, text, visibility="visible", media=None, **where):
        blocks.append(Block(block_no=len(blocks) + 1, kind=kind, text=text, visibility=visibility, media=media, locator=DocLocator(**where)))

    parse = {DOCX: _docx, XLSX: _xlsx, PPTX: _pptx}[item.detected_type]
    unit, count = parse(data, add)
    embedded = []
    for n in z.namelist():
        if EMBEDDED.match(n):
            body = z.read(n)
            mime = detect(body, mimetypes.guess_type(n)[0] or "application/octet-stream")
            if adapters.for_type(mime):
                embedded.append((posixpath.basename(n), body))
            else:  # no adapter reads it: kept in the original, and the LLM and reviewers are told it is there (§5)
                add("unparsed", None, media=Media(ref=f"artifact:{item.artifact_id}#{n}", mime=mime), section="embedded objects")
    expected, covered, gaps = _coverage(z, blocks)
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="parser", quality={unit: count, "paragraphs": expected},
                         cross_checks=["displayed_formatting", "text_of_every_xml_part"],
                         coverage=AdapterCoverage(unit="paragraphs", expected=expected, covered=covered, gaps=gaps),
                         blocks=blocks, embedded=embedded)


# --- Word ------------------------------------------------------------------------------------
def _run_hidden(r) -> bool:
    f = r.font
    white = f.color is not None and f.color.type is not None and str(f.color.rgb) == "FFFFFF"
    return bool(f.hidden) or white or (f.size is not None and f.size.pt < 2)


def _docx(data, add):
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import parse_xml
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph
    from docx.text.run import Run

    doc = Document(io.BytesIO(data))
    path: list[tuple[int, str]] = []
    group: list[tuple[int, str]] = []  # (element number, text) of the paragraphs being collected
    inserted: list[str] = []
    n = 0
    skip = {qn("w:txbxContent"), FALLBACK}  # a text box's paragraphs are read on their own; a fallback is a copy

    def runs(p_el):
        """The paragraph's own runs: also inside insertions, hyperlinks, content controls and fields."""
        for r in p_el.iter(qn("w:r")):
            ups = []
            for a in r.iterancestors():
                if a is p_el:
                    break
                ups.append(a.tag)
            if not skip & set(ups):
                yield Run(r, None), qn("w:ins") in ups

    def text_of(el) -> str:
        return "\n".join(t for p in el.iter(qn("w:p")) if not skip & {a.tag for a in p.iterancestors()} - {el.tag}
                         if (t := "".join(r.text for r, _ in runs(p)).strip()))

    def section():
        return " > ".join(t for _, t in path) or "body"

    def flush():
        nonlocal group
        if group:
            add("text", "\n".join(t for _, t in group), section=section(), line_start=group[0][0], line_end=group[-1][0])
        group = []

    def paragraph(el):
        nonlocal n, path
        own = list(runs(el))
        hidden = [r.text for r, _ in own if r.text and _run_hidden(r)]
        visible = "".join(r.text for r, _ in own if not (r.text and _run_hidden(r)))
        inserted.extend(r.text for r, ins in own if ins and r.text)
        if not (visible.strip() or hidden):
            return
        n += 1
        p = Paragraph(el, doc)
        style = p.style.name if p.style is not None else ""
        level = 0 if style == "Title" else int(m.group(1)) if (m := re.match(r"Heading (\d)", style)) else None
        if level is not None:
            flush()
            path = [x for x in path if x[0] < level] + [(level, visible.strip())]
        if visible.strip():
            group.append((n, visible.strip()))
        for h in hidden:
            add("text", h, "hidden", section=section(), line_start=n, line_end=n)

    def walk(parent):
        nonlocal n
        for el in parent.iterchildren():
            if el.tag == qn("w:tbl"):
                flush()
                n += 1
                rows = [[text_of(tc) for tc in tr.iterchildren(qn("w:tc"))] for tr in el.iterchildren(qn("w:tr"))]
                if rows:
                    add("table", md_table(rows), section=section(), line_start=n, line_end=n)
            elif el.tag == qn("w:p"):
                paragraph(el)
            elif el.tag in (qn("w:sdt"), qn("w:sdtContent"), qn("w:customXml")):  # content controls and custom XML wrap paragraphs
                walk(el)

    body = doc.element.body
    walk(body)
    flush()
    boxes = [t for b in body.iter(qn("w:txbxContent")) if not any(a.tag == FALLBACK for a in b.iterancestors()) if (t := text_of(b))]
    if boxes:
        add("text", "\n".join(boxes), section="text boxes")
    for rel in doc.part.rels.values():  # headers, footers, footnotes and endnotes are parts of their own
        kind = {RT.HEADER: "header", RT.FOOTER: "footer", RT.FOOTNOTES: "footnotes", RT.ENDNOTES: "endnotes"}.get(rel.reltype)
        if kind and not rel.is_external and (t := text_of(parse_xml(rel.target_part.blob))):
            add("text", t, section=kind)
    if inserted:
        add("text", f"Inserted text (tracked change): {''.join(inserted).strip()}", "metadata", section="tracked changes")
    deleted = "".join(t.text or "" for t in body.iter(qn("w:delText")))
    if deleted.strip():
        add("text", f"Deleted text (tracked change): {deleted.strip()}", "metadata", section="tracked changes")
    for pr in body.iter(qn("wp:docPr")):
        if alt := (pr.get("descr") or "").strip():
            add("text", f"Alt text: {alt}", "metadata", section="alt text")
    try:
        for c in doc.comments:
            add("text", f"Comment by {c.author}: {c.text}", "metadata", section="comments")
    except (AttributeError, KeyError):
        pass
    return "elements", n


# --- Excel -------------------------------------------------------------------------------------
def _cell_hidden(c) -> bool:
    """Formatting that hides a value the cell holds: a font the colour of the fill (white on none), a tiny font, or `;;;`."""
    font, fill = c.font, c.fill
    rgb = font.color.rgb if font and font.color is not None else None
    rgb = rgb[-6:].upper() if isinstance(rgb, str) else None
    bg = fill.fgColor.rgb if fill is not None and fill.fill_type == "solid" and fill.fgColor is not None else None
    bg = bg[-6:].upper() if isinstance(bg, str) else "FFFFFF"
    tiny = font is not None and font.sz is not None and font.sz < 2
    return rgb == bg or tiny or re.fullmatch(r";;;?", c.number_format or "") is not None


def _xlsx(data, add):
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter

    values = load_workbook(io.BytesIO(data), data_only=True)
    wb = load_workbook(io.BytesIO(data))
    for ws in wb.worksheets:
        shown = values[ws.title]
        sheet_hidden = ws.sheet_state != "visible"
        rows, hidden, notes = {}, [], []
        for row in ws.iter_rows():
            for c in row:
                v = shown[c.coordinate].value
                v = c.value if v is None else v
                if c.comment:
                    notes.append(f"{c.coordinate}: {c.comment.text}")
                if v is None or str(v) == "":
                    continue
                if not sheet_hidden and (_cell_hidden(c) or ws.row_dimensions[c.row].hidden or ws.column_dimensions[c.column_letter].hidden):
                    hidden.append(f"{c.coordinate}: {v}")
                    continue
                rows.setdefault(c.row, {})[c.column] = str(v)
        if rows:
            cols = max(col for r in rows.values() for col in r)
            first, last = min(rows), max(rows)
            table = [[rows.get(r, {}).get(col, "") for col in range(1, cols + 1)] for r in range(first, last + 1)]
            add("table", md_table(table), "hidden" if sheet_hidden else "visible", sheet=ws.title,
                section=f"A{first}:{get_column_letter(cols)}{last}")
        if hidden:
            add("text", "\n".join(hidden), "hidden", sheet=ws.title)
        if notes:
            add("text", "\n".join(notes), "metadata", sheet=ws.title)
    return "sheets", len(wb.worksheets)


# --- PowerPoint ---------------------------------------------------------------------------------
def _shapes(shapes):
    """Every shape, also those inside groups (at any depth)."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _shapes(sh.shapes)
        else:
            yield sh


def _pptx(data, add):
    from pptx import Presentation

    prs = Presentation(io.BytesIO(data))
    for n, slide in enumerate(prs.slides, 1):
        visibility = "hidden" if slide._element.get("show") == "0" else "visible"
        texts = []
        for shape in _shapes(slide.shapes):
            if shape.has_text_frame and shape.text_frame.text.strip():
                texts.append(shape.text_frame.text.strip())
            if getattr(shape, "has_table", False) and shape.has_table:
                add("table", md_table([[c.text for c in r.cells] for r in shape.table.rows]), visibility, slide=n)
        if texts:
            add("text", "\n".join(texts), visibility, slide=n)
        if slide.has_notes_slide and (note := slide.notes_slide.notes_text_frame.text.strip()):
            add("text", note, "metadata", slide=n)
        alts = [d for el in slide._element.iter(f"{{{P}}}cNvPr") if (d := (el.get("descr") or "").strip())]
        comments = ["".join(nodes) for rel in slide.part.rels.values() if "omment" in rel.reltype.rsplit("/", 1)[-1] and not rel.is_external
                    for nodes in _texts(etree.fromstring(rel.target_part.blob))]
        if alts:
            add("text", "\n".join(f"Alt text: {a}" for a in alts), "metadata", slide=n)
        if comments:
            add("text", "\n".join(f"Comment: {c}" for c in comments if c.strip()), "metadata", slide=n)
    return "slides", len(prs.slides)
