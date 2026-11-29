"""Fixes from independent review 4: each test is one of that review's probes, inverted to state the correct behaviour."""
import threading
import time

import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.core import messages as m
from reqagent.observability import tracing
from reqagent.orchestrator.usage import case_usage
from reqagent.stores import records as rec
from tests.conformance.fakes import EVIDENCE_TEXT, FakeLayers
from tests.conformance.scenario import load_scenario
from tests.conftest import clean
from tests.orchestrator.crash import ProcessKilled
from tests.orchestrator.driver import CONFIG, config_with, drive, package_event, sent, start

pytestmark = pytest.mark.timeout(120)
CASE = "RC-2026-0142"
LIVE1, PAST = "task-RC-2026-0142-live-0001", "task-RC-2026-0142-past-0001"
QUICK = config_with(task_deadline_minutes={a: 0.01 for a in CONFIG.limits.task.deadline_minutes})


def _wrap(obj, name, fn):
    real = getattr(obj, name)
    setattr(obj, name, lambda *a, **k: fn(real, *a, **k))


def _spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


def _fresh(pg, sc, layers, config=None):
    """A new process picking the case up: a new runner, same layers and database."""
    return start(pg, sc, layers, config)[2]


# P1: usage comes from the log, so a crash can't lose it
def test_usage_is_the_same_with_or_without_a_crash(pg):
    def scenario():
        sc = load_scenario("approve_round1")
        sc.rounds[0].agents[LIVE1] = "failed:tool_error,answered"
        return sc
    drive(pg, scenario())
    baseline = case_usage(pg, CASE)
    clean(pg)
    sc = scenario()
    layers = FakeLayers(sc)
    crashed = []
    _wrap(layers.agents, "run", lambda real, cmd: (lambda r: (crashed.append(1), (_ for _ in ()).throw(ProcessKilled("x")))[1]
                                                    if cmd.task_id == LIVE1 and cmd.attempt == 2 and not crashed else r)(real(cmd)))
    _, layers, runner = start(pg, sc, layers)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    runner = _fresh(pg, sc, layers)
    runner.resume(CASE)
    p = runner.pending(CASE)
    runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]))
    assert rec.get_case(pg, CASE)["state"] == "done" and case_usage(pg, CASE) == baseline


# P2-P5: valid keys and URLs may contain spaces
@pytest.mark.parametrize("where", ["result_key", "review_pack_key", "published_url", "feedback_key"])
def test_keys_and_urls_with_spaces_are_fine(pg, where):
    layers = FakeLayers(load_scenario("approve_round1"))
    if where == "result_key":
        _wrap(layers.agents, "run", lambda real, cmd: real(cmd).model_copy(update={"result_key": f"case/{CASE}/results/T4 verdicts.json"}))
    elif where == "review_pack_key":
        _wrap(layers.consolidation, "run", lambda real, cmd: real(cmd).model_copy(update={"review_pack_key": f"case/{CASE}/outputs/review pack v1.json"}))
    elif where == "published_url":
        _wrap(layers.publisher, "publish", lambda real, cmd: (lambda r: r.model_copy(update={"published": [
            p.model_copy(update={"url": f"https://wiki.example.com/GenAI DLP/{p.kind}-v1"}) for p in r.published]}))(real(cmd)))
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    d = layers.review_decision(1, p["review_id"], p["run_id"])
    if where == "feedback_key":
        d = d.model_copy(update={"feedback_key": f"case/{CASE}/reviews/rev r1.json"})
    runner.resume_with(CASE, d)
    assert rec.get_case(pg, CASE)["state"] == "done" and not rec.failures(pg, CASE)


# P6: a reply that isn't a message at all is invalid_reply
@pytest.mark.parametrize("bad", [lambda cmd: {"status": "answered"}, lambda cmd: m.Usage()])
def test_agent_reply_that_is_not_a_message_is_invalid(pg, bad):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.agents, "run", lambda real, cmd: bad(cmd) if cmd.task_id == LIVE1 else real(cmd))
    drive(pg, "approve_round1", layers)
    assert [f["reason_code"] for f in rec.failures(pg, CASE) if f["task_id"] == LIVE1] == ["invalid_reply"] * 3
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_context_reply_that_is_not_a_message_is_invalid(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.context.run = lambda cmd: {"event": "context.completed"}
    _, _, runner = drive(pg, "approve_round1", layers)
    assert rec.get_run(pg, f"run-{CASE}-01")["state"] == "failed"
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["invalid_reply"] * 3


# P7: the close-reason fetch is bounded and retried
def _closed():
    sc = load_scenario("approve_round1")
    sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    return sc


def test_close_reason_fetch_is_bounded(pg):
    sc = _closed()
    layers = FakeLayers(sc)
    _wrap(layers.review_channel, "decision", lambda real, c, r: (time.sleep(4), real(c, r))[1])
    _, layers, runner = start(pg, sc, layers, config_with(tool_timeout_seconds=0.2))
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    started = time.time()
    runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]))
    assert time.time() - started < 2.5 and rec.get_case(pg, CASE)["state"] == "failed"
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"deadline_missed"}


def test_close_reason_fetch_error_is_retried(pg):
    sc = _closed()
    layers = FakeLayers(sc)
    calls = []
    real = layers.review_channel.decision
    layers.review_channel.decision = lambda c, r: (calls.append(1), (_ for _ in ()).throw(ConnectionError("down")) if len(calls) == 1 else real(c, r))[1]
    drive(pg, sc, layers)
    assert rec.get_case(pg, CASE)["state"] == "closed" and len(calls) == 2
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["internal_error"]


# P8: only the case's own channels may decide
def test_decision_from_a_channel_not_set_for_the_case_is_refused(pg):
    sc, layers, runner = start(pg, "approve_round1")
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    with pytest.raises(PermissionError):
        runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]).model_copy(update={"channel": "carrier-pigeon"}))
    assert runner.pending(CASE) == p


# P9: an attempt already recorded as failed is never sent again after a crash
@pytest.mark.parametrize("how", ["layer_error", "deadline"])
def test_attempt_recorded_as_failed_is_not_resent_after_a_crash(pg, monkeypatch, how):
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    calls = []  # every attempt that reached the agents layer for LIVE1
    if how == "layer_error":
        _wrap(layers.agents, "run", lambda real, cmd: (calls.append(cmd.attempt), (_ for _ in ()).throw(ValueError("down")))[1]
              if cmd.task_id == LIVE1 else real(cmd))
    else:
        layers.delays = {LIVE1: [2.0, 2.0, 2.0]}
        _wrap(layers.agents, "run", lambda real, cmd: (calls.append(cmd.attempt), real(cmd))[1] if cmd.task_id == LIVE1 else real(cmd))
    real_rf = rec.record_failure
    crashed = []

    def rf(*a, **k):
        real_rf(*a, **k)
        if k.get("key") == f"{LIVE1}:3" and not crashed:
            crashed.append(1)
            raise ProcessKilled("after the final failure was recorded")
    monkeypatch.setattr(rec, "record_failure", rf)
    _, layers, runner = start(pg, sc, layers, QUICK)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    monkeypatch.setattr(rec, "record_failure", real_rf)
    layers.delays = {}
    _fresh(pg, sc, layers, QUICK).resume(CASE)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert calls == [1, 2, 3]  # never a fourth send, before or after the crash
    assert t["state"] == "failed" and t["attempts"] == 3


def test_logged_command_keeps_its_deadline_when_resent(pg):
    """A command logged before a crash keeps its logged deadline; if it has passed, the attempt counts as missed."""
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    crashed = []
    _wrap(layers.agents, "run", lambda real, cmd: (crashed.append(1), (_ for _ in ()).throw(ProcessKilled("x")))[1]
          if cmd.task_id == LIVE1 and not crashed else real(cmd))
    _, layers, runner = start(pg, sc, layers, QUICK)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    time.sleep(1.0)  # past the 0.6 s deadline of the logged attempt 1
    _fresh(pg, sc, layers, QUICK).resume(CASE)
    assert (LIVE1, "deadline_missed") in [(f["task_id"], f["reason_code"]) for f in rec.failures(pg, CASE)]
    assert [c.attempt for c in sent(layers, m.AgentRun) if c.task_id == LIVE1] == [2]


# P10: waiting for the reviewer is not a failure
def test_review_wait_span_is_not_failed(pg):
    exporter = _spans()
    drive(pg, "approve_round1")
    statuses = {s.attributes["status"] for s in exporter.get_finished_spans() if s.name == "orchestrator.review"}
    assert statuses == {"ok"}


# P11: the per-case lock is created once, even by two threads at the same moment
def test_first_submits_at_the_same_moment_share_one_lock(pg, monkeypatch):
    sc, layers, runner = start(pg, "approve_round1")
    real_new = runner._new_lock
    monkeypatch.setattr(runner, "_new_lock", lambda: (time.sleep(0.2), real_new())[1])  # widen the window
    errors = []

    def go(mid):
        try:
            runner.submit(package_event(sc, sc.packages[0], message_id=mid))
        except BaseException as e:  # noqa: BLE001
            errors.append(repr(e))
    threads = [threading.Thread(target=go, args=(f"msg-0000000{i}",)) for i in (1, 2)]
    [t.start() for t in threads]
    [t.join(60) for t in threads]
    assert not errors and len(sent(layers, m.ContextRun)) == 1 and len(sent(layers, m.AgentRun)) == 4


# P12: a case that failed says so when someone tries to resume it (resuming a failed case is not built yet)
def test_resume_of_a_failed_case_fails_cleanly(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.review_channel.post_review = lambda cmd: (_ for _ in ()).throw(ConnectionError("down"))
    _, layers, runner = drive(pg, "approve_round1", layers)
    with pytest.raises(NotImplementedError, match="failed"):
        runner.resume(CASE)


# P13: publish.completed must report what was asked: version, status, hash
@pytest.mark.parametrize("change", [{"version": 99}, {"status": "approved"}, {"content_sha256": "f" * 64}])
def test_publish_reply_with_wrong_version_status_or_hash_is_invalid(pg, change):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.publisher, "publish", lambda real, cmd: (lambda r: r.model_copy(update={"published": [
        p.model_copy(update=change) for p in r.published]}))(real(cmd)))
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))
    # recorded as invalid; the draft still goes to review without repository links (§4.11)
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"invalid_reply"}
    assert [r.published for r in sent(layers, m.ReviewRequest)] == [[]]


# P14: replies for another run are invalid
@pytest.mark.parametrize("port,method", [("consolidation", "run"), ("context", "update")])
def test_reply_for_another_run_is_invalid(pg, port, method):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(getattr(layers, port), method, lambda real, cmd: real(cmd).model_copy(update={"run_id": "run-RC-2026-0142-77"}))
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "failed" and rec.failures(pg, CASE)[-1]["reason_code"] == "invalid_reply"


# P15: a layer's error text never reaches the failure records (it may carry content)
def test_layer_error_text_is_not_stored(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.agents, "run", lambda real, cmd: (_ for _ in ()).throw(ValueError(f"could not parse {EVIDENCE_TEXT!r}"))
          if cmd.task_id == LIVE1 else real(cmd))
    drive(pg, "approve_round1", layers)
    details = [f["detail"] for f in rec.failures(pg, CASE)]
    assert details and all(EVIDENCE_TEXT not in d for d in details) and all("ValueError" in d for d in details)


# P16: another task's body is never forwarded
def test_wrong_task_body_is_a_task_failure(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.context, "agent_task", lambda real, case, task: real(case, PAST) if task == LIVE1 else real(case, task))
    _, layers, _ = drive(pg, "approve_round1", layers)
    assert not [c for c in sent(layers, m.AgentRun) if c.task_id == LIVE1]
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["reason_code"]) == ("failed", "invalid_reply")


# P17: every attempt is counted and traced, including one whose task body could not be fetched
def test_failed_body_fetch_attempts_are_counted_and_traced(pg):
    exporter = _spans()
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.context, "agent_task", lambda real, case, task: (_ for _ in ()).throw(KeyError(task)) if task == LIVE1 else real(case, task))
    drive(pg, "approve_round1", layers)
    spans = [s for s in exporter.get_finished_spans() if s.name == "orchestrator.agent_run" and s.attributes.get("task_id") == LIVE1]
    assert [s.attributes["status"] for s in spans] == ["failed"] * 3
    assert {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]["attempts"] == 3


def test_failed_attempts_of_other_commands_are_traced(pg):
    exporter = _spans()
    layers = FakeLayers(load_scenario("approve_round1"))
    calls = []
    real = layers.context.run
    layers.context.run = lambda cmd: (calls.append(1), (_ for _ in ()).throw(KeyError("bug")) if len(calls) == 1 else real(cmd))[1]
    drive(pg, "approve_round1", layers)
    attempts = [(s.attributes["attempt"], s.attributes["status"]) for s in exporter.get_finished_spans() if s.name == "orchestrator.context_attempt"]
    assert attempts == [(1, "failed"), (2, "ok")]


# P18: consolidation's tool usage is counted too
def test_consolidation_tool_usage_is_counted(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.consolidation, "run", lambda real, cmd: real(cmd).model_copy(update={"usage": {
        "llm_calls": 7, "policy_agent": {"llm_calls": 2, "tool_calls": {"policy_registry.read": 2}}}}))
    drive(pg, "approve_round1", layers)
    u = case_usage(pg, CASE)
    assert u["tool_calls"]["policy_registry.read"] == 2 and u["llm_calls"] == 4 + 7


# the review post's retries carry their attempt number
def test_review_post_retries_carry_their_attempt(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real, seen = layers.review_channel.post_review, []
    layers.review_channel.post_review = lambda cmd: (seen.append(cmd.attempt), (_ for _ in ()).throw(ConnectionError("x")) if len(seen) < 3 else real(cmd))[1]
    drive(pg, "approve_round1", layers)
    assert seen == [1, 2, 3] and rec.get_case(pg, CASE)["state"] == "done"
