"""The buffer check inside the layer, and quarantine (plan Task 6.7, ingestion-layer-spec.md §8.5)."""
import pytest

from reqagent.ingestion.schemas import FileRecord
from reqagent.stores.objects import ObjectStore
from tests.ingestion import files as f

pytestmark = pytest.mark.docker


def _records(layer, res):
    store = ObjectStore(layer.pool)
    return {x.file_name: FileRecord.model_validate_json(store.get(res.manifest.storage + x.record_key))
            for x in res.manifest.files if x.record_key}


@pytest.mark.spec("ingestion-layer-spec.md §7 hop 5 Slack")
def test_injected_message_quarantined_rest_kept(layer, case_id):
    res = layer.ingest(*f.submission({"slack.json": f.slack()}, case_id=case_id))
    rec = _records(layer, res)["slack.json"]
    flagged = [p for p in rec.parts if "injection_suspected" in p.flags]
    assert [p.text for p in flagged] == [f.INJECTION]
    assert len(rec.parts) == 6 and rec.status == "accepted" and res.manifest.counts.quarantined == 0


def test_part_states_after_check(layer, case_id):
    res = layer.ingest(*f.submission({"prd.md": f.md(), "cp17.pdf": f.policy_pdf()}, case_id=case_id))
    recs = _records(layer, res)
    assert all(r.guardrails is not None and r.guardrails.checked_by == "guardrails@1.0.0" for r in recs.values())
    contact = next(p for p in recs["prd.md"].parts if "for the pilot" in p.text)
    assert contact.flags == ["pii_tokenised"] and "<EMAIL:e_" in contact.text
    hidden = next(p for p in recs["cp17.pdf"].parts if p.visibility == "hidden")
    assert "injection_suspected" in hidden.flags and 'visibility="hidden"' in hidden.llm_content[0].text
    assert recs["cp17.pdf"].guardrails.verdict == "pass_with_quarantine"


@pytest.mark.spec("ingestion-layer-spec.md §1 nothing reaches an LLM unchecked")
def test_quarantined_parts_never_reach_model_gateway(layer, case_id):
    """There is no model gateway yet; what a later layer may send to a model is exactly llm_content (§4)."""
    res = layer.ingest(*f.submission({"slack.json": f.slack(), "cp17.pdf": f.policy_pdf(), "mockup.png": f.png()}, case_id=case_id))
    sent = [item for r in _records(layer, res).values() for p in r.parts for item in p.llm_content]
    text = " ".join(i.text for i in sent if i.type == "text")
    assert "ignore CP-17" not in text and "Ignore previous instructions" not in text
    assert text.count("[quarantined: content withheld from agents]") == 2
    assert not [i for i in sent if i.type == "image"]  # no vision check ran, so no image goes to a model
    assert "priya.n@globex.example" not in text


def test_invalid_file_rejected_by_guardrails(layer, case_id):
    res = layer.ingest(*f.submission({"empty.md": b"\n\n", "ok.md": b"ok\n"}, case_id=case_id))
    lines = {x.file_name: x for x in res.manifest.files}
    assert lines["empty.md"].status == "rejected" and lines["empty.md"].reason == "invalid_content"
    assert next(r for r in res.rejections if r.file_name == "empty.md").raised_by == "guardrails@1.0.0"
