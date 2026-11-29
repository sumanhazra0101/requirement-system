"""Fixes from independent review 6: each test is one of that review's probes, inverted to state the correct behaviour."""
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.core import messages as m
from reqagent.observability import tracing
from reqagent.stores import records as rec
from tests.conformance.fakes import NOW, FakeLayers
from tests.conformance.scenario import load_scenario
from tests.orchestrator.crash import ProcessKilled
from tests.orchestrator.driver import drive, package_event, sent, start

pytestmark = pytest.mark.timeout(120)
CASE = "RC-2026-0142"
LIVE1 = "task-RC-2026-0142-live-0001"


def _spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


# P1, P8: a task body that is not an agent_task, or is for another agent, is a task failure (invalid_reply)
@pytest.mark.parametrize("bad", [lambda real, c, t: None, lambda real, c, t: [1],
                                 lambda real, c, t: real(c, t).model_copy(update={"agent": "precedent"})])
def test_bad_task_body_is_a_task_failure(pg, bad):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.context.agent_task
    layers.context.agent_task = lambda c, t: bad(real, c, t) if t == LIVE1 else real(c, t)
    drive(pg, "approve_round1", layers)
    assert not [c for c in sent(layers, m.AgentRun) if c.task_id == LIVE1]
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["reason_code"], t["attempts"]) == ("failed", "invalid_reply", 3)
    assert rec.get_case(pg, CASE)["state"] == "done"


# P2: one dispatch may not name the same task twice
def test_duplicate_task_ids_in_a_dispatch_are_refused(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.context.run

    def run(cmd):
        r = real(cmd)
        dup = r.dispatch.tasks[0].model_copy(update={"agent": "precedent"})
        return r.model_copy(update={"dispatch": r.dispatch.model_copy(update={"tasks": r.dispatch.tasks + [dup]})})
    layers.context.run = run
    _, layers, _ = drive(pg, "approve_round1", layers)
    assert rec.get_run(pg, f"run-{CASE}-01")["state"] == "failed" and not sent(layers, m.AgentRun)
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"invalid_reply"}


# P3: an approval updates both the case context and past data (§4.2 step 10)
@pytest.mark.parametrize("updated", [[], ["case_context"]])
def test_context_update_that_left_something_out_is_invalid(pg, updated):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.context.update
    layers.context.update = lambda cmd: real(cmd).model_copy(update={"updated": updated})
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "failed" and rec.failures(pg, CASE)[-1]["reason_code"] == "invalid_reply"


# P4: a review post already recorded as failed is not posted again after a crash
def test_failed_review_post_is_not_reposted_after_a_crash(pg, monkeypatch):
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    calls, real_post = [], layers.review_channel.post_review
    layers.review_channel.post_review = lambda cmd: (calls.append(cmd.attempt), (_ for _ in ()).throw(ConnectionError("x"))
                                                     if len(calls) == 1 else real_post(cmd))[1]
    real, crashed = rec.record_failure, []

    def rf(*a, **k):
        real(*a, **k)
        if k.get("step") == "review_post" and not crashed:
            crashed.append(1)
            raise ProcessKilled("x")
    monkeypatch.setattr(rec, "record_failure", rf)
    sc, layers, runner = start(pg, sc, layers)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    monkeypatch.undo()
    fresh = start(pg, sc, layers)[2]
    fresh.resume(CASE)
    assert calls == [1, 2] and fresh.pending(CASE)


# P5: every recorded failure is also a failed span (§4.5)
def test_refused_dispatch_is_traced_as_failed(pg):
    exporter = _spans()
    drive(pg, "depends_on_loop")
    assert [s.attributes.get("reason_code") for s in exporter.get_finished_spans() if s.attributes.get("status") == "failed"] == ["invalid_reply"]


def test_dependency_failed_task_is_traced(pg):
    exporter = _spans()
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents["task-RC-2026-0142-research-0001"] = "failed:tool_error"
    drive(pg, sc)
    [span] = [s for s in exporter.get_finished_spans() if s.attributes.get("task_id") == "task-RC-2026-0142-live-0002"]
    assert (span.attributes["status"], span.attributes["reason_code"]) == ("failed", "dependency_failed")


# P6: a hold is checked against its command like any reply
def test_hold_for_another_case_is_invalid(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.consolidation.run = lambda cmd: m.ConsolidationHeld(event="consolidation.held", case_id="RC-OTHER", round=9,
                                                               hold_id="h", findings=[])
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "failed"
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"invalid_reply"}


# P7: a failed final publish fails cleanly: recorded, the case waits in publishing_final for a person
def test_failed_final_publish_fails_cleanly(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.publisher.publish
    layers.publisher.publish = lambda cmd: m.PublishFailed(event="publish.failed", case_id=cmd.case_id, round=cmd.round,
                                                           mode=cmd.mode, reason="tool_unavailable", detail="x",
                                                           failed_at=NOW) if cmd.mode == "approved" else real(cmd)
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "publishing_final"
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["tool_unavailable"] * 3
    with pytest.raises(NotImplementedError, match="failed"):
        start(pg, "approve_round1", layers)[2].resume(CASE)
