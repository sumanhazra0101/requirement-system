"""Document builder, canonical JSON (consolidation-layer-spec.md K9 Canonical JSON, After approval; plan Task 10.8, D30)."""
import hashlib
import json
from datetime import datetime, timezone

import pytest

from reqagent.consolidation import schemas as s
from reqagent.consolidation.render import json_doc
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K9")
AT = datetime(2026, 10, 16, 14, 2, 10, tzinfo=timezone.utc)
SPEC_BRD = fx.spec("Canonical JSON#1")


def _build(kind="brd", state=None, **kw):
    intake, src = fx.round1_sources()
    return json_doc.build(kind, state or fx.round1_state(), intake, src, policies=fx.POLICIES, version=1, generated_at=AT, **kw)


def test_brd_valid_against_schema():
    brd = _build()
    s.BRD.model_validate(brd)
    assert (brd["doc_id"], brd["title"], brd["status"], brd["approval"]) == ("brd-RC-2026-0142", SPEC_BRD["title"], "draft", None)  # D30
    got = {r["req_id"]: r for r in brd["requirements"]}
    for want in SPEC_BRD["requirements"]:
        r = got[want["req_id"]]
        assert [(w["text"], w["cite"]) for w in r["why"]] == [(w["text"], w["cite"]) for w in want["why"]], want["req_id"]
        assert (r["checks"], r["tracked_in"], r["criticality"], r["unverified"]) == \
            (want["checks"], want["tracked_in"], want["criticality"], want["unverified"]), want["req_id"]
        assert [x["mark"] for x in r["marks"]] == [x["mark"] for x in want["marks"]], want["req_id"]
        assert (r["title"], r["user_need"], r["conclusion"], r["marks"]) == \
            (want["title"], want["user_need"], want["conclusion"], want["marks"]), want["req_id"]
    assert brd["summary"] == SPEC_BRD["summary"]
    assert {k: v["where"] for k, v in brd["evidence"].items()} == {k: v["where"] for k, v in SPEC_BRD["evidence"].items()}
    assert brd["evidence"]["F5"]["quote"] == "No earlier decision found."
    assert brd["open_questions"] == SPEC_BRD["open_questions"] and brd["review_notes"] == SPEC_BRD["review_notes"]
    assert {k: (v["kind"], v.get("part_id") or v.get("task_id") or v.get("policy_id")) for k, v in brd["evidence"].items()} == \
        {k: (v["kind"], v.get("part_id") or v.get("task_id") or v.get("policy_id")) for k, v in SPEC_BRD["evidence"].items()}
    assert brd["evidence"]["E2"]["speaker"] == SPEC_BRD["evidence"]["E2"]["speaker"]
    assert brd["evidence"]["P1"]["quote"] == SPEC_BRD["evidence"]["P1"]["quote"]


def test_erd_fields():
    erd = _build("erd")
    s.ERD.model_validate(erd)
    fr02 = erd["requirements"][0]
    assert (fr02["type"], fr02["details"], fr02["estimate"]) == ("FR", "Channel: browser upload · Enforcement: block · Tracked in DLP-482", None)
    assert fr02["acceptance_criteria"] == fx.draft_answer("T4")["requirements"][0]["acceptance_criteria"]
    assert erd["evidence"] == _build()["evidence"] and erd["doc_id"] == "erd-RC-2026-0142"


def test_section_order():
    assert list(_build()) == list(SPEC_BRD)
    assert list(_build()["requirements"][0]) == list(SPEC_BRD["requirements"][0])


def test_hash_stable_for_same_content():
    a, b = _build(), _build()
    assert a["content_sha256"] == b["content_sha256"]
    body = {k: v for k, v in a.items() if k != "content_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    assert a["content_sha256"] == hashlib.sha256(canonical).hexdigest() == json_doc.content_hash(a)
    state = fx.round1_state()
    state.requirements[0] = state.requirements[0].model_copy(update={"goal": "Another goal."})
    assert _build(state=state)["content_sha256"] != a["content_sha256"]


def test_decisions_made_in_review_after_approval():
    state = fx.round1_state()
    state.accounting = s.FeedbackAccounting.model_validate(fx.spec("5.3 K4 Feedback accounting#1"))
    intake, src = fx.round1_sources()
    intake = intake.model_copy(update={"round": 2, "feedback": [s.m.FeedbackItem.model_validate(f) for f in fx.FB_R1]})
    src.feedback_role = "requirement_owner"
    approval = s.Approval(approved_by_role="requirement_owner", approved_at=AT, round=2)
    brd = json_doc.build("brd", state, intake, src, policies=fx.POLICIES, version=2, generated_at=AT, approval=approval)
    assert brd["status"] == "approved" and brd["approval"]["approved_by_role"] == "requirement_owner"
    rows = [(d["round"], d["comment"], d["by_role"], d["req_ids"]) for d in brd["decisions_in_review"]]
    assert rows == [(1, f["comment"], "requirement_owner", r["req_ids"])
                    for f, r in zip(fx.FB_R1, fx.spec("5.3 K4 Feedback accounting#1")["feedback_resolution"])]
