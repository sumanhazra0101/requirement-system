"""The Guardrails hold during consolidation (architecture-overview.md §4.10, arrows 10-13; plan O.6)."""
import pytest

from reqagent.core import messages as m
from reqagent.orchestrator.runner import AlreadyDecided
from reqagent.stores import records as rec
from tests.conformance.scenario import load_scenario
from tests.orchestrator.driver import drive, package_event, sent, start

pytestmark = pytest.mark.spec("architecture-overview.md §4.10")
CASE = "RC-2026-0142"
COMMENT = "Use the person's token, not the address."


def _to_hold(pg, scenario="hold_round1"):
    sc, layers, runner = start(pg, scenario)
    runner.submit(package_event(sc, sc.packages[0]))
    return sc, layers, runner, runner.pending(CASE)


def test_a10_held_puts_the_case_in_held_and_asks_only_ids_and_classes(pg):
    _, layers, runner, pending = _to_hold(pg)
    assert rec.get_case(pg, CASE)["state"] == "held"
    assert (pending["kind"], pending["hold_id"], pending["finding_ids"]) == ("hold", f"hold-{CASE}-r1-01", ["gr-r1-01"])


def test_a11_request_goes_to_the_class_owner_from_configuration(pg):
    _, layers, _, pending = _to_hold(pg)
    [req] = sent(layers, m.GuardrailReviewRequest)
    assert (req.owner_role, req.finding_ids, [str(c) for c in req.classes]) == ("privacy_owner", ["gr-r1-01"], ["personal_data"])
    assert [(c.type, c.target) for c in req.channels] == [("inbox", "role:privacy_owner")]
    assert pending["owner_role"] == "privacy_owner"


def test_a12_every_finding_decided_once_by_the_owner(pg):
    _, layers, runner, pending = _to_hold(pg)
    good = layers.hold_decision(pending)
    for bad, error in [(good.model_copy(update={"decisions": []}), ValueError),
                       (good.model_copy(update={"decisions": good.decisions * 2}), ValueError),
                       (good.model_copy(update={"role": "requirement_owner"}), PermissionError),
                       (good.model_copy(update={"hold_id": "hold-other"}), LookupError)]:
        with pytest.raises(error):
            runner.resume_hold(CASE, bad)
        assert runner.pending(CASE) == pending
    runner.resume_hold(CASE, good)
    with pytest.raises(AlreadyDecided):
        runner.resume_hold(CASE, good.model_copy(update={"decided_by": "u-priv-2"}))


def test_a13_resume_carries_the_owner_decisions_and_the_round_completes(pg):
    _, layers, _ = drive(pg, "hold_round1")
    [resume] = sent(layers, m.ConsolidationResume)
    assert (resume.hold_id, [(d.finding_id, d.decision, d.comment) for d in resume.decisions]) == (
        f"hold-{CASE}-r1-01", [("gr-r1-01", "fix", COMMENT)])
    moves = rec.transitions(pg, CASE)
    assert ("consolidating", "held") in moves and ("held", "consolidating") in moves and rec.get_case(pg, CASE)["state"] == "done"
    with pg.connection() as conn:  # the owner's comment is forwarded, never kept by the orchestrator
        assert COMMENT not in str(conn.execute("SELECT envelope FROM app.events").fetchall())


def test_only_person_asked_before_the_review_is_the_class_owner(pg):
    sc, layers, runner = start(pg, "hold_round1")
    runner.submit(package_event(sc, sc.packages[0]))
    kinds = []
    while p := runner.pending(CASE):
        kinds.append(p["kind"])
        if p["kind"] == "hold":
            runner.resume_hold(CASE, layers.hold_decision(p))
        else:
            runner.resume_with(CASE, layers.review_decision(p["round"], p["review_id"], p["run_id"]))
    assert kinds == ["hold", "review"]


def test_a_second_hold_in_the_same_round_is_asked_again(pg):
    sc = load_scenario("hold_round1")
    r = sc.rounds[0]
    r.holds.append([{"finding_id": "gr-r1-02", "class": "secrets", "req_id": "FR-04", "location": {"field": "statement"}}])
    r.hold_decisions.append([{"finding_id": "gr-r1-02", "decision": "allow", "reason": "A placeholder, not a real key."}])
    _, layers, _ = drive(pg, sc)
    assert [(q.hold_id, q.owner_role) for q in sent(layers, m.GuardrailReviewRequest)] == [
        (f"hold-{CASE}-r1-01", "privacy_owner"), (f"hold-{CASE}-r1-02", "security_owner")]
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_hold_reply_for_another_case_is_invalid(pg):
    from tests.conformance.fakes import FakeLayers

    layers = FakeLayers(load_scenario("hold_round1"))
    layers.consolidation.run = lambda cmd: m.ConsolidationHeld(event="consolidation.held", case_id="RC-OTHER", round=1,
                                                               hold_id="h", findings=[])
    drive(pg, "hold_round1", layers)
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"invalid_reply"}
