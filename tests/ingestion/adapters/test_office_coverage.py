"""Office: nothing dropped silently (ingestion-layer-spec.md §5). Text in tracked insertions, content controls, headers,
footers, text boxes and grouped shapes becomes blocks; coverage is counted from the file's own XML, so text the parser
missed makes it incomplete; embedded objects no adapter reads become `unparsed` blocks; external links are unsafe."""
import io
import zipfile

import pytest
from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from reqagent.ingestion.adapters import office
from reqagent.ingestion.to_buffer import build
from tests.ingestion import files as f
from tests.ingestion.adapters.helpers import ok, rejected, run, settings

OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 504


def _texts(result) -> str:
    return "\n".join(b.text or "" for b in result.blocks)


def _rezip(data: bytes, extra: dict[str, bytes], replace: dict[str, bytes] | None = None) -> bytes:
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in src.infolist():
            z.writestr(item, (replace or {}).get(item.filename, src.read(item)))
        for name, body in extra.items():
            z.writestr(name, body)
    return out.getvalue()


def rich_docx() -> bytes:
    d = Document()
    d.add_paragraph("Plain body line.")
    p = d.add_paragraph("Before the change. ")
    p._p.append(parse_xml(f'<w:ins {nsdecls("w")} w:id="1" w:author="Leo" w:date="2026-10-14T10:00:00Z">'
                          '<w:r><w:t>Inserted: block contractors too.</w:t></w:r></w:ins>'))
    d.element.body.insert(len(d.element.body) - 1, parse_xml(
        f'<w:sdt {nsdecls("w")}><w:sdtPr/><w:sdtContent><w:p><w:r><w:t>Content control: pilot in Pune.</w:t></w:r></w:p>'
        '</w:sdtContent></w:sdt>'))
    box = d.add_paragraph("Anchor line.")
    box._p.append(parse_xml(
        f'<w:r {nsdecls("w")} xmlns:v="urn:schemas-microsoft-com:vml"><w:pict><v:shape><v:textbox><w:txbxContent>'
        '<w:p><w:r><w:t>Text box: German screenshots too.</w:t></w:r></w:p></w:txbxContent></v:textbox></v:shape></w:pict></w:r>'))
    d.sections[0].header.paragraphs[0].text = "Header: Globex confidential."
    d.sections[0].footer.paragraphs[0].text = "Footer: page owner Leo Martins."
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def grouped_pptx() -> bytes:
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    group = slide.shapes.add_group_shape()
    group.shapes.add_textbox(Inches(1), Inches(1), Inches(3), Inches(1)).text_frame.text = "Grouped: block uploads."
    inner = group.shapes.add_group_shape()
    inner.shapes.add_textbox(Inches(1), Inches(2), Inches(3), Inches(1)).text_frame.text = "Nested group: warn contractors."
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


@pytest.mark.spec("ingestion-layer-spec.md §5 Office")
def test_docx_text_outside_plain_paragraphs_is_read():
    data = rich_docx()
    r = ok(run("prd.docx", data)[0])
    text = _texts(r)
    for quote in ("Plain body line.", "Before the change.", "Inserted: block contractors too.", "Content control: pilot in Pune.",
                  "Text box: German screenshots too.", "Header: Globex confidential.", "Footer: page owner Leo Martins."):
        assert quote in text, quote
    inserted = [b for b in r.blocks if b.visibility == "metadata" and "Inserted" in b.text]
    assert inserted and inserted[0].text.startswith("Inserted text (tracked change):")
    header = next(b for b in r.blocks if "Header:" in b.text)
    assert header.locator.section == "header"
    assert r.coverage.covered == r.coverage.expected and r.coverage.gaps == []


def test_pptx_grouped_shapes_are_read():
    r = ok(run("deck.pptx", grouped_pptx())[0])
    assert "Grouped: block uploads." in _texts(r) and "Nested group: warn contractors." in _texts(r)
    assert r.coverage.covered == r.coverage.expected


def test_coverage_counts_the_files_own_text(monkeypatch):
    """Coverage does not trust the parser: text in the file that no block holds makes it incomplete."""
    real = office._docx
    monkeypatch.setattr(office, "_docx", lambda data, add: real(data, lambda *a, **k: None if "Header" in (a[1] or "") else add(*a, **k)))
    result, item = run("prd.docx", rich_docx())
    r = ok(result)
    assert r.coverage.covered < r.coverage.expected and [g.from_ for g in r.coverage.gaps] == ["word/header1.xml"]
    record = build(r, item, settings())
    assert not record.coverage.complete and record.coverage.unexplained_gaps == 1


def test_xlsx_shape_text_the_parser_cannot_read_is_reported():
    drawing = (b'<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
               b'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><xdr:twoCellAnchor><xdr:sp><xdr:txBody>'
               b'<a:p><a:r><a:t>Discount: 28%</a:t></a:r></a:p></xdr:txBody></xdr:sp></xdr:twoCellAnchor></xdr:wsDr>')
    result, item = run("pricing.xlsx", _rezip(f.xlsx(), {"xl/drawings/drawing1.xml": drawing}))
    r = ok(result)
    assert "Discount: 28%" not in _texts(r) and [g.from_ for g in r.coverage.gaps] == ["xl/drawings/drawing1.xml"]
    assert not build(r, item, settings()).coverage.complete


def test_embedded_object_is_unparsed_not_rejected():
    data = _rezip(rich_docx(), {"word/embeddings/oleObject1.bin": OLE})
    r = ok(run("withole.docx", data)[0])
    [obj] = [b for b in r.blocks if b.kind == "unparsed"]
    assert obj.media.mime == "application/x-ole-storage" and obj.media.ref.endswith("#word/embeddings/oleObject1.bin")
    assert r.embedded == []  # not sent to the Gateway, where it would be rejected as unsupported


def test_embedded_object_through_the_layer(layer, case_id):
    res = layer.ingest(*f.submission({"withole.docx": _rezip(rich_docx(), {"word/embeddings/oleObject1.bin": OLE})}, case_id=case_id))
    assert res.status == "accepted" and res.rejections == [] and res.manifest.files[0].coverage_complete


EXTERNAL = (b'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            b'<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/%s" '
            b'Target="https://evil.example/x" TargetMode="External"/></Relationships>')


@pytest.mark.parametrize("name,data,rels", [
    ("prd.docx", rich_docx, "word/_rels/settings.xml.rels"),  # a remote template
    ("deck.pptx", grouped_pptx, "ppt/slides/_rels/slide2.xml.rels"),
])
def test_external_links_in_word_and_powerpoint_unsafe(name, data, rels):
    rej = rejected(run(name, _rezip(data(), {rels: EXTERNAL % b"attachedTemplate"}))[0], "unsafe_content")
    assert "external" in rej.detail and "evil.example" in rej.detail


def test_external_hyperlink_is_fine():
    d = Document()
    p = d.add_paragraph("See the docs.")
    rid = d.part.relate_to("https://docs.vendor.example", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                           is_external=True)
    p._p.append(parse_xml(f'<w:hyperlink {nsdecls("w", "r")} r:id="{rid}"><w:r><w:t>vendor docs</w:t></w:r></w:hyperlink>'))
    buf = io.BytesIO()
    d.save(buf)
    r = ok(run("links.docx", buf.getvalue())[0])
    assert "vendor docs" in _texts(r)


def test_xlsx_formatting_that_hides_values():
    """Displayed against held values (§5 cross-check): a `;;;` format, a fill-coloured font and a tiny font hide a value."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.append(["Seat", "Price"])
    ws.append(["Employee", 12])
    ws["C1"], ws["C1"].number_format = "format hides me", ";;;"
    ws["C2"], ws["C2"].font, ws["C2"].fill = "font as fill", Font(color="FF336699"), PatternFill("solid", fgColor="FF336699")
    ws["D1"], ws["D1"].font = "tiny", Font(sz=1)
    ws["D2"], ws["D2"].font = "dark is fine", Font(color="FF000000")
    ws["E1"], ws["E1"].font, ws["E1"].fill = "white on navy", Font(color="FFFFFFFF"), PatternFill("solid", fgColor="FF000080")
    buf = io.BytesIO()
    wb.save(buf)
    r = ok(run("pricing.xlsx", buf.getvalue())[0])
    [hidden] = [b for b in r.blocks if b.visibility == "hidden"]
    assert hidden.text.splitlines() == ["C1: format hides me", "D1: tiny", "C2: font as fill"]
    table = next(b.text for b in r.blocks if b.kind == "table")
    assert "dark is fine" in table and "white on navy" in table
