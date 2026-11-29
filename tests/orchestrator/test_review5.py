"""Fixes from independent review 5: each test is one of that review's probes, inverted to state the correct behaviour."""
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.core import messages as m
from reqagent.core.enums import CaseState
from reqagent.observability import tracing
from reqagent.orchestrator.runner import Runner
from reqagent.stores import records as rec
from tests.conformance.fakes import EVIDENCE_TEXT, NOW, FakeLayers
from tests.conformance.scenario import load_scenario
from tests.orchestrator.crash import ProcessKilled
from tests.orchestrator.driver import drive, package_event, sent, start
from tests.orchestrator.test_runner import _other_case

pytestmark = pytest.mark.timeout(120)
CASE = "RC-2026-0142"
LIVE1, PAST = "task-RC-2026-0142-live-0001", "task-RC-2026-0142-past-0001"


def _closed():
    sc = load_scenario("approve_round1")
    sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    return sc


def _spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


# H1: an answer already in the log is used, without fetching anything again
def test_logged_answer_is_used_even_if_the_context_layer_is_down_on_recovery(pg, monkeypatch):
    sc = load_scenario("approve_round1")
    real_sts, crashed = rec.set_task_state, []
    monkeypatch.setattr(rec, "set_task_state", lambda pool, task_id, *a, **k: (crashed.append(1), (_ for _ in ()).throw(ProcessKilled("x")))[1]
                        if task_id == LIVE1 and not crashed else real_sts(pool, task_id, *a, **k))
    _, layers, runner = start(pg, sc)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    monkeypatch.setattr(rec, "set_task_state", real_sts)
    real_at = layers.context.agent_task
    layers.context.agent_task = lambda c, t: (_ for _ in ()).throw(ConnectionError("down")) if t == LIVE1 else real_at(c, t)
    start(pg, sc, layers)[2].resume(CASE)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["attempts"]) == ("answered", 1) and not rec.get_failure(pg, f"{LIVE1}:1")
    assert [c.attempt for c in sent(layers, m.AgentRun) if c.task_id == LIVE1] == [1]


# H2: a finalize already answered is used, without fetching the close reason again
def test_logged_finalize_is_used_even_if_the_review_service_is_down_on_recovery(pg, monkeypatch):
    sc = _closed()
    real, crashed = rec.set_case_state, []
    monkeypatch.setattr(rec, "set_case_state", lambda pool, case_id, new: (crashed.append(1), (_ for _ in ()).throw(ProcessKilled("x")))[1]
                        if new == CaseState.publishing_final and not crashed else real(pool, case_id, new))
    sc, layers, runner = start(pg, sc)
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    with pytest.raises(ProcessKilled):
        runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]))
    monkeypatch.setattr(rec, "set_case_state", real)
    layers.review_channel.decision = lambda c, r: (_ for _ in ()).throw(ConnectionError("down"))
    start(pg, sc, layers)[2].resume(CASE)
    assert rec.get_case(pg, CASE)["state"] == "closed" and not rec.failures(pg, CASE)


# H3: a dispatch may only name tasks of its own case
@pytest.mark.parametrize("which", ["another_case_existing", "another_case_format"])
def test_task_ids_must_belong_to_the_case(pg, which):
    if which == "another_case_existing":
        drive(pg, "approve_round1")
    other = _other_case("approve_round1", "RC-2026-0999")
    other.rounds[0].context.tasks = load_scenario("approve_round1").rounds[0].context.tasks  # RC-2026-0142's task IDs
    drive(pg, other)
    assert rec.get_run(pg, "run-RC-2026-0999-01")["state"] == "failed"
    assert rec.failures(pg, "RC-2026-0999")[0]["reason_code"] == "invalid_reply"
    if which == "another_case_existing":
        assert {t["task_id"]: t["state"] for t in rec.tasks_for_case(pg, CASE)}[PAST] == "not_found"  # untouched


# M1: a decision recorded just before a crash is applied when the case is resumed
def test_recorded_decision_is_applied_on_recovery(pg, monkeypatch):
    sc, layers, runner = start(pg, load_scenario("approve_round1"))
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    monkeypatch.setattr(Runner, "_resume", lambda self, c, f: (_ for _ in ()).throw(ProcessKilled("after logging")))
    with pytest.raises(ProcessKilled):
        runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]))
    monkeypatch.undo()
    start(pg, sc, layers)[2].resume(CASE)
    assert rec.get_case(pg, CASE)["state"] == "done"


# M2: a failure reply is checked against its command too, and its free text is not kept
def test_failure_reply_for_another_run_is_invalid_and_its_detail_not_kept(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    cp = m.Checkpoint(key="case/RC-OTHER/checkpoints/x.json", after_step="C3", next_step="C4")
    layers.context.run = lambda cmd: m.ContextFailed(event="context.failed", run_id="run-RC-OTHER-07", case_id="RC-OTHER",
                                                     reason="tool_error", detail=EVIDENCE_TEXT, checkpoint=cp, failed_at=NOW)
    drive(pg, "approve_round1", layers)
    fs = rec.failures(pg, CASE)
    assert {f["reason_code"] for f in fs} == {"invalid_reply"} and all(f["checkpoint_key"] is None for f in fs)
    with pg.connection() as conn:
        assert EVIDENCE_TEXT not in str(conn.execute("SELECT * FROM app.failures").fetchall() + conn.execute("SELECT envelope FROM app.events").fetchall())


def test_own_failure_reply_detail_is_not_kept(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.context.run = lambda cmd: m.ContextFailed(event="context.failed", run_id=cmd.run_id, case_id=cmd.case_id,
                                                     reason="tool_error", detail=EVIDENCE_TEXT, checkpoint=None, failed_at=NOW)
    drive(pg, "approve_round1", layers)
    with pg.connection() as conn:
        assert EVIDENCE_TEXT not in str(conn.execute("SELECT * FROM app.failures").fetchall() + conn.execute("SELECT envelope FROM app.events").fetchall())
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["tool_error"] * 3


# L1: an access-grant error is reported as what it is, and bounded
def test_grant_error_is_an_internal_error(pg):
    sc, layers, runner = start(pg, load_scenario("approve_round1"))
    runner._deps.grants = lambda c, t, a: (_ for _ in ()).throw(RuntimeError("identity down"))
    runner.submit(package_event(sc, sc.packages[0]))
    f = rec.get_failure(pg, f"{LIVE1}:1")
    assert f["reason_code"] == "internal_error" and "task body is not valid" not in f["detail"]


# L2: failed review-post attempts are traced; a not_found answer is traced as not_found
def test_failed_review_post_attempts_are_traced(pg):
    exporter = _spans()
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.review_channel.post_review = lambda cmd: (_ for _ in ()).throw(ConnectionError("down"))
    drive(pg, "approve_round1", layers)
    posts = [s.attributes["status"] for s in exporter.get_finished_spans() if s.name == "orchestrator.review_post_attempt"]
    assert posts == ["failed"] * 3


def test_not_found_answer_span_status(pg):
    exporter = _spans()
    drive(pg, "approve_round1")
    [span] = [s for s in exporter.get_finished_spans() if s.name == "orchestrator.agent_run" and s.attributes.get("task_id") == PAST]
    assert span.attributes["status"] == "not_found"


# L3: consolidation must give every output a content hash
def test_output_without_a_hash_is_invalid(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real_run = layers.consolidation.run
    layers.consolidation.run = lambda cmd: real_run(cmd).model_copy(update={"outputs": [
        o.model_copy(update={"content_sha256": None}) for o in real_run(cmd).outputs]})
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "failed" and rec.failures(pg, CASE)[-1]["reason_code"] == "invalid_reply"


# L4, L6: once the case is failed, a replayed step does nothing and the case says it failed
@pytest.mark.parametrize("where", ["finalize", "consolidate"])
def test_replay_after_the_case_failed_does_nothing(pg, monkeypatch, where):
    sc = _closed() if where == "finalize" else load_scenario("approve_round1")
    layers = FakeLayers(sc)
    failed = lambda cmd: m.ConsolidationFailed(event="consolidation.failed", case_id=CASE, round=1, reason="tool_error",  # noqa: E731
                                               detail="x", checkpoint=None, failed_at=NOW)
    if where == "consolidate":
        layers.consolidation.run = failed
    real, crashed = rec.set_case_state, []
    monkeypatch.setattr(rec, "set_case_state", lambda pool, case_id, new: (real(pool, case_id, new), crashed.append(1),
                        (_ for _ in ()).throw(ProcessKilled("x")))[2] if new == CaseState.failed and not crashed else real(pool, case_id, new))
    sc, layers, runner = start(pg, sc, layers)
    if where == "finalize":
        runner.submit(package_event(sc, sc.packages[0]))
        layers.consolidation.finalize = failed
        p = runner.pending(CASE)
        with pytest.raises(ProcessKilled):
            runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]))
    else:
        with pytest.raises(ProcessKilled):
            runner.submit(package_event(sc, sc.packages[0]))
    monkeypatch.undo()
    before = rec.transitions(pg, CASE)
    fresh = start(pg, sc, layers)[2]
    fresh.resume(CASE)
    assert rec.transitions(pg, CASE) == before and rec.get_case(pg, CASE)["state"] == "failed"
    with pytest.raises(NotImplementedError, match="failed"):
        fresh.resume(CASE)


# L5: a decision sent again after the case finished is still checked
def test_decision_resent_after_finish_is_checked(pg):
    sc, layers, runner = drive(pg, "approve_round1")
    with pytest.raises(LookupError):
        runner.resume_with(CASE, layers.decisions[f"rev-{CASE}-r1"].model_copy(update={"run_id": "run-bogus-99"}))
    runner.resume_with(CASE, layers.decisions[f"rev-{CASE}-r1"])  # the same decision again: accepted, no effect
