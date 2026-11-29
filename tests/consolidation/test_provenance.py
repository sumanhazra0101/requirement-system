"""Provenance index and review pack (consolidation-layer-spec.md K10, §5.4; plan Task 10.10, GAP-016, GAP-022)."""
import re

import pytest

from reqagent.consolidation import provenance as pv
from reqagent.consolidation import schemas as s
from reqagent.consolidation.render import json_doc
from tests.consolidation import fixtures as fx
from tests.consolidation.test_document_json import AT

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K10")


def _pack(state=None, **kw):
    state = state or fx.round1_state()
    intake, src = fx.round1_sources()
    brd = json_doc.build("brd", state, intake, src, policies=fx.POLICIES, version=1, generated_at=AT)
    return pv.review_pack(state, intake, src, brd, version=1, **kw)


def test_every_requirement_traceable_to_parts():
    state = fx.round1_state()
    intake, src = fx.round1_sources()
    got = pv.provenance(state.requirements, intake, src, version=1)
    assert got.model_dump(mode="json") == fx.spec("K10 Provenance and review pack#1")


def test_review_pack_lists():
    pack = _pack().model_dump(mode="json", by_alias=True, exclude_none=True)
    want = fx.spec("K10 Provenance and review pack#2")
    for key in ("case_id", "round", "review_pack_version", "requirements", "open_questions", "policy_marks", "critic_notes",
                "unverified", "pending_estimates", "feedback_resolution", "feedback_types"):
        assert pack[key] == want[key], key
    assert pack["rationales"]["FR-04"] == want["rationales"]["FR-04"] and set(pack["rationales"]) == set(want["rationales"])
    assert pack.get("changes_since_last_round") is None
    assert (pack["not_drafted"], pack["rules_only"], pack["policy_unchecked"], pack["allowed_findings"]) == ([], [], [], [])


def test_review_pack_lists_what_was_not_done():
    state = fx.round1_state()
    state.not_drafted, state.rules_only = ["T12"], ["FR-09"]
    state.policy = state.policy.model_copy(update={"policy_flags": [s.m.PolicyFlag(req_id="FR-09", policy_id="POL-SEC-017", mark="policy_unchecked")]})
    state.allowed = [s.AllowedFinding(finding_id="gr-r1-01", **{"class": "personal_data"}, req_id="FR-07", reason="a public address")]
    pack = _pack(state)
    assert (pack.not_drafted, pack.rules_only, pack.policy_unchecked) == (["T12"], ["FR-09"], ["FR-09"])
    assert pack.allowed_findings[0].reason == "a public address"


def test_citation_links_well_formed():
    link = pv.citation_link("RC-2026-0142", "part_4be1c09d_e1_0042")
    assert link == "/cases/RC-2026-0142/parts/part_4be1c09d_e1_0042"
    assert re.fullmatch(r"/cases/RC-\d{4}-\d{4}/parts/part_[0-9a-f]{8}_e\d+_\d{4}", link)


def test_changes_since_last_round():
    """Round 2 against round 1 (§5.4): what changed, because of which feedback or re-run, which marks went."""
    before, after = fx.round1_state(), fx.round1_state()
    answers = fx.round2_answers()
    after.requirements = sorted([r for t in ("T4", "T7", "T9") for r in s.DraftOutput.model_validate(answers[t]).requirements],
                                key=lambda r: int(r.req_id[3:]))
    after.policy = after.policy.model_copy(update={"policy_flags": []})
    after.accounting = s.FeedbackAccounting.model_validate(fx.spec("5.3 K4 Feedback accounting#1"))
    previous_pack = _pack(before)
    intake, src = fx.round1_sources()
    src.previous_pack, src.previous_draft = previous_pack.model_dump(mode="json", by_alias=True), [r.model_dump(by_alias=True) for r in before.requirements]
    src.questions = []  # T11-n1 is answered
    changes = pv.changes(after, src, version=2)
    want = fx.spec("5.4 K5–K7 and K9–K10 in round 2#1")["changes_since_last_round"]
    assert [(c.req_id, c.because) for c in changes.changed] == [(c["req_id"], c["because"]) for c in want["changed"]]
    assert changes.changed[0].what == want["changed"][0]["what"]
    assert (changes.from_version, changes.to_version, changes.added, changes.removed, changes.answered_questions) == (1, 2, [], [], ["T11-n1"])
    assert [m.model_dump() for m in changes.marks_removed] == want["marks_removed"]
