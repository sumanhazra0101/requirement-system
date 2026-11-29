"""Document builder, Markdown and PDF (consolidation-layer-spec.md K9: Markdown BRD and ERD, PDF; plan Task 10.9)."""
import io
import re
from datetime import datetime, timezone

import pdfplumber
import pytest

from reqagent.consolidation.render import markdown, pdf
from reqagent.consolidation.schemas import Approval, Closed
from reqagent.core.schema_registry import DOCS
from tests.consolidation import fixtures as fx
from tests.consolidation.test_document_json import _build

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K9")


def _spec_markdown(heading: str) -> str:
    text = (DOCS / "consolidation-layer-spec.md").read_text()
    return re.search(rf"#### {re.escape(heading)}\n\n.*?````markdown\n(.*?)````", text, re.S)[1]


def test_markdown_matches_spec_rendering_of_brd_v1():
    """The golden file is the spec's own rendering of its own canonical JSON (the hash written as the spec abbreviates it)."""
    doc = fx.spec("Canonical JSON#1") | {"content_sha256": "3f9a…c41e"}
    assert markdown.render(doc) == _spec_markdown("Markdown: the BRD, version 1")


def test_markdown_built_from_json_only():
    """Every text in the Markdown is in the JSON: change the JSON and the Markdown follows; nothing else is read."""
    doc = _build()
    doc["requirements"][0]["goal"] = "A goal that only the JSON has."
    assert "A goal that only the JSON has." in markdown.render(doc)
    erd = markdown.render(_build("erd"))
    assert erd.startswith("# Engineering Requirements Document: GenAI DLP for Globex\n")
    assert "| Details | Channel: browser upload · Enforcement: block · Tracked in DLP-482 |" in erd
    assert "| Estimate | Pending (engineering) |" in erd


def test_markdown_escapes_text():
    doc = _build()
    doc["requirements"][0]["goal"] = "<script>x</script> [click](http://evil.example) *bold* | pipe"
    out = markdown.render(doc)
    assert "\\<script>" in out and "[click](" not in out and "\\*bold\\*" in out and "\\| pipe" in out
    assert "<script>" not in out.replace("\\<", "")  # every "<" is escaped: no raw HTML


def _pages(data: bytes) -> list[str]:
    with pdfplumber.open(io.BytesIO(data)) as p:
        # the watermark's rotated letters would interleave with the lines: leave them out
        return [page.filter(lambda o: o.get("object_type") != "char" or o["size"] < 50).extract_text() or "" for page in p.pages]


def _watermarks(data: bytes) -> list[str]:
    with pdfplumber.open(io.BytesIO(data)) as p:
        return ["".join(c["text"] for c in page.chars if c["size"] > 50) for page in p.pages]


def test_pdf_has_watermark_on_draft():
    doc = _build()
    marks = _watermarks(pdf.render(markdown.render(doc), doc))
    assert len(marks) > 1 and set(marks) == {"DRAFT"}
    approved = _build(approval=Approval(approved_by_role="requirement_owner", approved_at=datetime(2026, 10, 19, tzinfo=timezone.utc), round=1))
    assert set(_watermarks(pdf.render(markdown.render(approved), approved))) == {""}
    closed = _build(closed=Closed(by_role="requirement_owner", reason="x", at_round=1))
    assert set(_watermarks(pdf.render(markdown.render(closed), closed))) == {"CLOSED, NOT APPROVED"}


def test_pdf_footer_has_hash():
    doc = _build()
    pages = _pages(pdf.render(markdown.render(doc), doc))
    for n, p in enumerate(pages, start=1):
        assert doc["content_sha256"] in p and f"page {n} of {len(pages)}" in p and "RC-2026-0142" in p
    assert "FR-02: Block uploads of source code to GenAI tools from managed browsers" in "\n".join(pages)


def _spec_with_allowed_differences(heading: str, doc: dict) -> str:
    """The spec's Markdown with only the differences allowed: the document ID has no version (D30); a quote keeps its
    source's punctuation (the spec's example adds a trailing period to two quotes); the ERD lists the evidence in full
    where the spec abbreviates it as "The same table as in the BRD"."""
    want = _spec_markdown(heading).replace(f"{doc['doc_id']}-v1", doc["doc_id"])
    for e in doc["evidence"].values():
        want = want.replace(f'"{e["quote"]}."', f'"{e["quote"]}"')
    if doc["doc"] == "brd":
        return want
    brd = _spec_with_allowed_differences("Markdown: the BRD, version 1", _build())
    want = want.replace("The same table as in the BRD, version 1.\n", brd[brd.index("| Ref | Where | Quote |"):])
    # Not closable by rule: the spec's ERD *Why* paraphrases the steps ("the PRD asks for it [E1]"), which K9 forbids
    # ("no model writes text here"). The line expected instead joins the spec's own BRD steps with their citations.
    for r in fx.spec("Canonical JSON#1")["requirements"]:
        joined = "**Why:** " + " ".join(f"{w['text'].rstrip('.')} [{w['cite']}]." for w in r["why"])
        want = re.sub(rf"(### {r['req_id']}:.*?\n)\*\*Why:\*\* [^\n]*", lambda m: m[1] + joined, want, count=1, flags=re.S)
    return want


def _diff(got: str, want: str) -> str:
    return "\n".join(f"{a!r}\n{b!r}\n" for a, b in zip(got.splitlines(), want.splitlines()) if a != b)[:4000]


@pytest.mark.parametrize("kind, heading, hash_", [("brd", "Markdown: the BRD, version 1", "3f9a…c41e"),
                                                   ("erd", "Markdown: the ERD, version 1", "8b21…07d3")])
def test_document_built_from_worked_example_renders_as_the_spec(kind, heading, hash_):
    """The full path: the spec's worked example (fixtures) through the document builder and the Markdown renderer equals
    the spec's own Markdown, with only the allowed differences (the hash written as the spec abbreviates it)."""
    doc = _build(kind) | {"content_sha256": hash_}
    got, want = markdown.render(doc), _spec_with_allowed_differences(heading, doc)
    assert got == want, _diff(got, want)


def test_brd_lists_scope_dependencies_and_background_apart_from_the_requirements():
    from reqagent.consolidation.schemas import DraftOutput

    state = fx.round1_state()
    t4 = DraftOutput(requirements=[], context_notes=[
        {"section": "dependency", "part_id": "part_4be1c09d_e1_0048", "quote": "Is that covered under DLP-482?"}])
    state = state.model_copy(update={"drafted": state.drafted | {"T4": t4}})
    md = markdown.render(_build(state=state))
    assert "## Dependencies" in md and "> Is that covered under DLP-482?" in md
    assert md.index("## Dependencies") < md.index("## Requirements")


def test_proposed_acceptance_criteria_say_so():
    state = fx.round1_state()
    reqs = [r.model_copy(update={"acceptance_criteria": ["A paste of source code into ChatGPT is blocked."],
                                 "acceptance_source": "proposed"}) if r.req_id == "FR-04" else r for r in state.requirements]
    md = markdown.render(_build("erd", state=state.model_copy(update={"requirements": reqs})))
    assert "proposed from the evidence, to confirm with the requirement owner" in md
