"""Feedback accounting (consolidation-layer-spec.md K4, §5.3; plan Task 10.4)."""
import pytest

from reqagent.consolidation import feedback_accounting as fa
from reqagent.consolidation import schemas as s
from reqagent.core import messages as m
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md §5.3")
PROVENANCE = fx.spec("K10 Provenance and review pack#1")  # round 1's: which tasks each requirement cited


def _round2():
    reqs = [r for a in fx.round2_answers().values() for r in s.DraftOutput.model_validate(a).requirements]
    feedback = [m.FeedbackItem.model_validate(f) for f in fx.FB_R1]
    cmd = fx.run_command(2)
    return feedback, cmd, reqs


def test_round_1_has_nothing_to_account_for():
    assert fa.account([], [], [], []).model_dump() == {"feedback_resolution": [], "missing": []}


def test_every_feedback_item_accounted():
    feedback, cmd, reqs = _round2()
    got = fa.account(feedback, cmd.feedback_ids, reqs, cmd.tasks, previous_provenance=PROVENANCE)
    expected = fx.spec("5.3 K4 Feedback accounting#1")
    assert [(r.feedback_id, r.status, r.req_ids) for r in got.feedback_resolution] == \
        [(r["feedback_id"], r["status"], r["req_ids"]) for r in expected["feedback_resolution"]]
    assert got.missing == [] and all(r.how for r in got.feedback_resolution)
    assert "T11-n1" in got.feedback_resolution[0].how  # the answered question is named


def test_unapplied_has_reason():
    feedback, cmd, reqs = _round2()
    reqs = [r for r in reqs if r.req_id != "FR-07"]  # the edit was not applied: FR-07 was not re-drafted
    got = fa.account(feedback, cmd.feedback_ids + ["fb-r1-09"], reqs, cmd.tasks, previous_provenance=PROVENANCE)
    fb2 = next(r for r in got.feedback_resolution if r.feedback_id == "fb-r1-02")
    assert fb2.status == "not_addressed" and fb2.reason and fb2.req_ids == []
    assert got.missing == ["fb-r1-09"]  # named by the command, not in the review record: nothing is dropped silently


def test_accept_flag_keeps_the_mark():
    fb = m.FeedbackItem(feedback_id="fb-r1-04", type="accept_flag", about={"req_id": "FR-07"}, comment="Logging is fine here.")
    got = fa.account([fb], ["fb-r1-04"], [], [])
    assert got.feedback_resolution[0].status == "addressed" and got.feedback_resolution[0].req_ids == ["FR-07"]


def test_recheck_counts_only_the_task_rerun_for_it():
    """A recheck is addressed by the re-run of a task the requirement cited, not by any task new this round: FR-04 citing
    live-0003 (the re-run of FR-09's live-0002) doesn't address a recheck of FR-04."""
    feedback, cmd, reqs = _round2()
    fr04 = next(r for r in reqs if r.req_id == "FR-04")
    steal = s.RationaleStep.model_validate({"n": 9, "type": "finding", "text": "DLP-517 is Done.", "source": {
        "task_id": fx.LIVE3, "source_id": "src-1", "quote": "Plugin traffic blocked by endpoint rule set 4.2"}})
    reqs = [r.model_copy(update={"rationale": [*r.rationale, steal]}) if r is fr04 else r for r in reqs]
    recheck = m.FeedbackItem(feedback_id="fb-r1-05", type="recheck", about={"req_id": "FR-04"}, comment="Check DLP-482 again.")
    got = fa.account([*feedback, recheck], [*cmd.feedback_ids, "fb-r1-05"], reqs, cmd.tasks, previous_provenance=PROVENANCE)
    assert [(r.feedback_id, r.status) for r in got.feedback_resolution][2:] == [("fb-r1-03", "addressed"), ("fb-r1-05", "not_addressed")]
