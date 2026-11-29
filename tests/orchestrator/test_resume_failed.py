"""A person resumes a failed run or case from its checkpoint (architecture-overview.md §4.3, §4.5; plan O.13)."""
import pytest

from reqagent.core import messages as m
from reqagent.stores import records as rec
from tests.conformance.fakes import NOW, FakeLayers
from tests.conformance.scenario import load_scenario
from tests.orchestrator.driver import drive, package_event, start

pytestmark = pytest.mark.spec("architecture-overview.md §4.5")
CASE = "RC-2026-0142"
ADMIN = "u-admin-1"


def _approve(runner, layers):
    while (p := runner.pending(CASE)) and p["kind"] == "review":
        runner.resume_with(CASE, layers.review_decision(p["round"], p["review_id"], p["run_id"]))


def _down_then_up(layers, port, method, fail):
    """The layer fails until `up` is set, as an outage a person waits out before resuming."""
    real, state = getattr(getattr(layers, port), method), {"up": False}
    setattr(getattr(layers, port), method, lambda *a: real(*a) if state["up"] else fail(*a))
    return state


def test_a_failed_consolidation_is_resumed_by_a_platform_admin(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    outage = _down_then_up(layers, "consolidation", "run", lambda cmd: m.ConsolidationFailed(
        event="consolidation.failed", case_id=CASE, round=1, reason="tool_unavailable", detail="x", checkpoint=None, failed_at=NOW))
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))
    assert rec.get_case(pg, CASE)["state"] == "failed"
    outage["up"] = True
    runner.resume_failed(CASE, by=ADMIN)
    _approve(runner, layers)
    assert rec.get_case(pg, CASE)["state"] == "done" and ("failed", "consolidating") in rec.transitions(pg, CASE)


def test_a_failed_context_run_is_resumed(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    outage = _down_then_up(layers, "context", "run", lambda cmd: m.ContextFailed(
        event="context.failed", run_id=cmd.run_id, case_id=CASE, reason="tool_unavailable", detail="x", checkpoint=None, failed_at=NOW))
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))
    assert rec.get_run(pg, f"run-{CASE}-01")["state"] == "failed"
    outage["up"] = True
    runner.resume_failed(CASE, by=ADMIN)
    _approve(runner, layers)
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_a_failed_archive_is_resumed(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    outage = _down_then_up(layers, "archive", "write", lambda cmd: (_ for _ in ()).throw(ConnectionError("down")))
    _, layers, runner = drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "archiving"
    outage["up"] = True
    runner.resume_failed(CASE, by=ADMIN)
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_only_a_platform_admin_may_resume_and_only_a_failed_case(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _down_then_up(layers, "consolidation", "run", lambda cmd: m.ConsolidationFailed(
        event="consolidation.failed", case_id=CASE, round=1, reason="tool_unavailable", detail="x", checkpoint=None, failed_at=NOW))
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))
    with pytest.raises(PermissionError):
        runner.resume_failed(CASE, by="u-rev-1")
    with pytest.raises(ValueError):
        drive(pg, "approve_round1")[2].resume_failed("RC-2026-0001", by=ADMIN)
