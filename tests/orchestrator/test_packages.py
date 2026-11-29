"""Several packages for one case (architecture-overview.md §4.6; plan O.11)."""
import pytest

from reqagent.core import messages as m
from reqagent.orchestrator.runner import CaseBusy
from reqagent.stores import records as rec
from tests.conformance.scenario import load_scenario
from tests.orchestrator.driver import package_event, sent, start

pytestmark = pytest.mark.spec("architecture-overview.md §4.6")
CASE = "RC-2026-0142"
P1, P2 = "pkg-2026-10-15-0007", "pkg-2026-10-21-0003"


def _approve_all(runner, layers):
    while (p := runner.pending(CASE)) and p["kind"] == "review":
        runner.resume_with(CASE, layers.review_decision(p["round"], p["review_id"], p["run_id"]))


def test_a_package_during_review_supersedes_it_and_the_case_consolidates_again(pg):
    sc, layers, runner = start(pg, "package_during_review")
    runner.submit(package_event(sc, P1))
    first = runner.pending(CASE)
    runner.submit(package_event(sc, P2))  # arrives during the review
    second = runner.pending(CASE)
    assert (first["review_id"], second["review_id"], second["round"]) == (f"rev-{CASE}-r1", f"rev-{CASE}-r2", 2)
    with pytest.raises(LookupError):  # the superseded review can no longer be decided
        runner.resume_with(CASE, layers.review_decision(1, first["review_id"], first["run_id"]))
    _approve_all(runner, layers)
    assert rec.get_case(pg, CASE)["state"] == "done"
    runs = [(r["run_id"], r["round"], r["started_by"], r["package_id"]) for r in rec.runs_for_case(pg, CASE)]
    assert runs == [(f"run-{CASE}-01", 1, "package.ingested", P1), (f"run-{CASE}-02", 2, "package.ingested", P2)]
    assert ("awaiting_review", "collecting") in rec.transitions(pg, CASE)
    assert [c.event.package_id for c in sent(layers, m.ContextRun)] == [P1, P2]
    r2 = sent(layers, m.ConsolidationRun)[1]
    assert (r2.round, r2.feedback_ids, [o.key for o in r2.previous_outputs]) == (
        2, [], [f"case/{CASE}/outputs/brd_v1.json", f"case/{CASE}/outputs/erd_v1.json"])
    assert [t.task_id for t in r2.tasks] == ["task-RC-2026-0142-live-0002"]
    assert [(r.mode, {d.version for d in r.documents}) for r in sent(layers, m.PublishRequest)] == [
        ("draft", {1}), ("draft", {2}), ("approved", {3})]


def test_a_package_after_done_starts_a_new_version(pg):
    sc, layers, runner = start(pg, "package_during_review")
    runner.submit(package_event(sc, P1))
    _approve_all(runner, layers)
    assert rec.get_case(pg, CASE)["state"] == "done"
    runner.submit(package_event(sc, P2))  # after done
    _approve_all(runner, layers)
    assert rec.get_case(pg, CASE)["state"] == "done" and ("done", "collecting") in rec.transitions(pg, CASE)
    assert [(r.mode, {d.version for d in r.documents}) for r in sent(layers, m.PublishRequest)] == [
        ("draft", {1}), ("approved", {2}), ("draft", {3}), ("approved", {4})]


def test_the_same_package_again_is_processed_once(pg):
    sc, layers, runner = start(pg, "package_during_review")
    runner.submit(package_event(sc, P1))
    runner.submit(package_event(sc, P1))
    assert len(sent(layers, m.ContextRun)) == 1 and runner.pending(CASE)["review_id"] == f"rev-{CASE}-r1"


def test_a_package_during_a_hold_waits(pg):
    sc = load_scenario("hold_round1")
    sc.packages.append(P2)
    sc, layers, runner = start(pg, sc)
    runner.submit(package_event(sc, sc.packages[0]))
    assert runner.pending(CASE)["kind"] == "hold"
    with pytest.raises(CaseBusy):
        runner.submit(package_event(sc, P2))
