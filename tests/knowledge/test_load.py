"""Loading with the ingestion adapters (plan Task K.2)."""
from datetime import date

from reqagent.ingestion.schemas import DocLocator, TextLocator
from reqagent.knowledge.load import load
from tests.capabilities.fakes import MemoryObjects
from tests.ingestion import files as f
from tests.knowledge.helpers import DOC, PRODUCTS, write_md


def test_pdf_and_docx_load_with_locators(tmp_path):
    (tmp_path / "policy.pdf").write_bytes(f.policy_pdf())
    (tmp_path / "scope.docx").write_bytes(f.docx())
    objects = MemoryObjects()
    loaded = {doc.doc_id: (doc, record) for doc, record in load(tmp_path, PRODUCTS, objects=objects)}
    assert set(loaded) == {"policy", "scope"}
    pdf_doc, pdf = loaded["policy"]
    assert {p.locator.page for p in pdf.parts if isinstance(p.locator, DocLocator)} == {1, 2}
    assert objects.get(pdf_doc.source_uri) == f.policy_pdf() and pdf_doc.source_uri.startswith("s3://reqagent-knowledge/products/")
    _, docx = loaded["scope"]
    assert any(p.locator.section and "Goals" in p.locator.section for p in docx.parts)


def test_front_matter_is_metadata_and_headings_split_parts(tmp_path):
    [(doc, record)] = load([write_md(tmp_path)], PRODUCTS)
    assert (doc.doc_id, doc.title, doc.version, doc.collection) == ("products-sample", "Sample product note", 1, "products")
    assert doc.metadata["as_of"] == str(date(2026, 10, 1)) and [s["id"] for s in doc.metadata["sources"]] == ["S1", "S2"]
    visible = [p for p in record.parts if p.visibility == "visible"]
    assert [p.locator.heading_path for p in visible] == [["Sample product note"], ["Sample product note", "Browser controls"],
                                                         ["Sample product note", "Licensing"]]
    browser = visible[1]
    assert isinstance(browser.locator, TextLocator) and "blocks paste" in browser.text and "warn before upload" in browser.text
    assert not any("doc_id:" in (p.text or "") for p in record.parts)  # front matter is metadata, never a part


def test_unchanged_file_skipped_by_hash(tmp_path):
    path = write_md(tmp_path)
    [(doc, _)] = load([path], PRODUCTS)
    assert load([path], PRODUCTS, known={doc.doc_id: (doc.sha256, doc.version)}) == []


def test_changed_file_new_version(tmp_path):
    path = write_md(tmp_path)
    [(v1, _)] = load([path], PRODUCTS)
    path.write_text(DOC.replace("per user per year", "per user per month"))
    [(v2, _)] = load([path], PRODUCTS, known={v1.doc_id: (v1.sha256, v1.version)})
    assert (v2.doc_id, v2.version) == (v1.doc_id, 2) and v2.sha256 != v1.sha256 and v2.source_uri != v1.source_uri
