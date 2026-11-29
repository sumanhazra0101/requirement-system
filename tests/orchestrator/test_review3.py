"""Fixes from independent review 3. Every test here fails on the code that review found the bug in."""
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.core import messages as m
from reqagent.observability import tracing
from reqagent.orchestrator.runner import AlreadyDecided, CaseBusy
from reqagent.stores import records as rec
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import load_scenario
from tests.orchestrator.crash import ProcessKilled
from tests.orchestrator.driver import CONFIG, config_with, drive, package_event, sent, start

pytestmark = pytest.mark.timeout(60)
CASE = "RC-2026-0142"
LIVE1, LIVE2, RESEARCH, PAST = ("task-RC-2026-0142-live-0001", "task-RC-2026-0142-live-0002",
                                "task-RC-2026-0142-research-0001", "task-RC-2026-0142-past-0001")
QUICK = {"task_deadline_minutes": {"precedent": 0.02, "live_system_verifier": 0.02, "external_research": 0.02, "policy": 0.02}}


def _wrap(obj, name, fn):
    real = getattr(obj, name)
    setattr(obj, name, lambda *a, **k: fn(real, *a, **k))


# B1: a spec-format policy mark is a mark, not content
def test_spec_format_policy_mark_does_not_wedge_the_case(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.consolidation, "run", lambda real, cmd: real(cmd).model_copy(update={"policy_flags": [
        m.PolicyFlag(req_id="FR-07", policy_id="POL-SEC-017", mark="Does not match policy",
                     reason="FR-07 accepts logging only; the policy requires blocking.")]}))
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "done"
    [req] = sent(layers, m.ReviewRequest)
    assert [(f.req_id, f.mark) for f in req.policy_flags] == [("FR-07", "does_not_match_policy")]
    with pg.connection() as conn:  # B12b: the verdict text never reaches the orchestrator's log
        assert "accepts logging only" not in str(conn.execute("SELECT envelope FROM app.events").fetchall())


# B2: an answer that came in time is not deadline_missed
def test_answer_in_time_is_not_counted_late_when_logging_is_slow(pg, monkeypatch):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.delays = {LIVE1: [0.9, 0.0]}  # just inside a 1.2 s deadline
    real_append = rec.append_event
    monkeypatch.setattr(rec, "append_event", lambda *a, **k: (time.sleep(0.4) if a[3] == "agent.completed" else None, real_append(*a, **k))[1])
    drive(pg, "approve_round1", layers, config_with(**QUICK))
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["attempts"]) == ("answered", 1)
    assert not rec.failures(pg, CASE)


# B4: a slow task-body fetch neither blocks the other tasks nor sends an expired command
def test_slow_body_fetch_does_not_block_or_expire_other_tasks(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.context, "agent_task", lambda real, case, task: (time.sleep(2.0) if task == LIVE1 else None, real(case, task))[1])
    drive(pg, "approve_round1", layers, config_with(**QUICK))  # 1.2 s deadline; the fetch alone takes 2 s
    assert not rec.failures(pg, CASE)
    for cmd in sent(layers, m.AgentRun):
        assert cmd.deadline > layers.received_at[id(cmd)], cmd.task_id
    assert all(t["attempts"] == 1 for t in rec.tasks_for_case(pg, CASE))


# B5: after a crash, a superseded attempt is never re-sent
def test_superseded_attempt_not_resent_after_a_crash(pg, monkeypatch):
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    layers.delays = {LIVE1: [3.0, 0.0]}  # attempt 1 times out; attempt 2 answers
    crashed = []

    def crash_after_attempt_2(real, cmd):
        reply = real(cmd)
        if cmd.task_id == LIVE1 and cmd.attempt == 2 and not crashed:
            crashed.append(1)
            raise ProcessKilled("after attempt 2 answered")
        return reply
    _wrap(layers.agents, "run", crash_after_attempt_2)
    _, layers, runner = start(pg, sc, layers, config_with(**QUICK))
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    runner.resume(CASE)
    assert [c.attempt for c in sent(layers, m.AgentRun) if c.task_id == LIVE1] == [1, 2, 2]  # attempt 2 again, never 1


# B6: a retried decision gets every check, and the first decision's values are the ones used
def test_retried_decision_after_a_crash_is_checked_and_the_first_values_win(pg, monkeypatch):
    sc, layers, runner = start(pg, "approve_round1")
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    first = layers.review_decision(1, p["review_id"], p["run_id"]).model_copy(update={"feedback_key": "case/RC-2026-0142/reviews/first.json"})
    real_invoke = runner.graph.invoke
    monkeypatch.setattr(runner.graph, "invoke", lambda *a, **k: (_ for _ in ()).throw(ProcessKilled("killed")))
    with pytest.raises(ProcessKilled):
        runner.resume_with(CASE, first)
    monkeypatch.setattr(runner.graph, "invoke", real_invoke)
    with pytest.raises(PermissionError):
        runner.resume_with(CASE, first.model_copy(update={"role": "submitter"}))
    runner.resume_with(CASE, first.model_copy(update={"feedback_key": "case/RC-2026-0142/reviews/second.json"}))
    assert sent(layers, m.ContextUpdate)[0].feedback_keys == ["case/RC-2026-0142/reviews/first.json"]


def test_two_decisions_at_once_the_winner_drives_the_outcome(pg):
    sc, layers, runner = start(pg, "approve_round1")
    runner.submit(package_event(sc, sc.packages[0]))
    p = runner.pending(CASE)
    approve = layers.review_decision(1, p["review_id"], p["run_id"])
    close = approve.model_copy(update={"decision": "closed", "close_reason": "No longer needed.", "channel": "email"})
    layers.decisions[p["review_id"]] = close  # the review service keeps whichever it accepted; checked below
    lost = []

    def decide(dec):
        try:
            runner.resume_with(CASE, dec)
        except AlreadyDecided:
            lost.append(dec.decision)
    threads = [threading.Thread(target=decide, args=(d,)) for d in (approve, close)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    won = {"approved", "closed"} - set(lost)
    assert len(lost) == 1 and rec.get_case(pg, CASE)["state"] == {"approved": "done", "closed": "closed"}[won.pop()]


# B3: two packages submitted at once never corrupt the case
def test_concurrent_submits_of_one_package_do_not_corrupt_the_case(pg):
    sc, layers, runner = start(pg, "approve_round1")
    errors = []

    def go(mid):
        try:
            runner.submit(package_event(sc, sc.packages[0], message_id=mid))
        except CaseBusy as e:
            errors.append(e)
    threads = [threading.Thread(target=go, args=(f"msg-0000000{i}",)) for i in (1, 2)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert runner.pending(CASE) and rec.get_case(pg, CASE)["state"] == "awaiting_review"
    assert runner.state(CASE)["package_ids"] == [sc.packages[0]] and len(sent(layers, m.ContextRun)) == 1


# B7: an archive that keeps failing leaves the case in archiving, with the failure recorded
def test_archive_failure_fails_cleanly(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.archive.write = lambda cmd: (_ for _ in ()).throw(OSError("archive store down"))
    _, _, runner = drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "archiving" and runner.state(CASE)["status"] == "failed"
    assert {f["step"] for f in rec.failures(pg, CASE)} == {"archive"}


# B8: a failing review post is a recorded, retried failure, bounded by a call deadline
def test_review_post_failure_is_retried_then_fails_cleanly(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    calls = []
    layers.review_channel.post_review = lambda cmd: (calls.append(1), (_ for _ in ()).throw(ConnectionError("channel down")))[1]
    _, _, runner = drive(pg, "approve_round1", layers)
    assert len(calls) == CONFIG.limits.task.attempts and runner.state(CASE)["status"] == "failed"
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["internal_error"] * len(calls)


# B9, B10: consolidation's reply is checked: no final flag, both documents, each with renditions
@pytest.mark.parametrize("change", [{"final": True}, {"outputs": []}])
def test_bad_consolidation_reply_is_invalid(pg, change):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.consolidation, "run", lambda real, cmd: real(cmd).model_copy(update=change))
    _, _, runner = drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "failed" and not sent(layers, m.ReviewRequest)
    assert rec.failures(pg, CASE)[-1]["reason_code"] == "invalid_reply"


def test_consolidation_output_without_renditions_is_invalid(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.consolidation, "run", lambda real, cmd: (lambda r: r.model_copy(update={
        "outputs": [o.model_copy(update={"renditions": None}) for o in r.outputs]}))(real(cmd)))
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, CASE)["state"] == "failed" and rec.failures(pg, CASE)[-1]["reason_code"] == "invalid_reply"


# B11: publish.completed is checked against what was asked
@pytest.mark.parametrize("change", [{"published": []}, {"round": 9}])
def test_bad_publish_reply_is_invalid(pg, change):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.publisher, "publish", lambda real, cmd: real(cmd).model_copy(update=change))
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))  # recorded as invalid; the draft still goes to review (§4.11)
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"invalid_reply"} and runner.pending(CASE)["kind"] == "review"


# agent reply_schema
def test_agent_reply_with_the_wrong_reply_schema_is_invalid(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.agents, "run", lambda real, cmd: real(cmd).model_copy(update={"reply_schema": "reqagent.other/1.0"}) if cmd.task_id == LIVE1 else real(cmd))
    drive(pg, "approve_round1", layers)
    assert (LIVE1, "invalid_reply") in [(f["task_id"], f["reason_code"]) for f in rec.failures(pg, CASE)]


# B13: usage is counted for every attempt, including loops and tool calls
def test_usage_counts_failed_attempts_and_all_kinds(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents[LIVE1] = "failed:tool_error,answered"
    layers = FakeLayers(sc)
    _wrap(layers.agents, "run", lambda real, cmd: real(cmd).model_copy(update={"usage": m.Usage(llm_calls=1, loops=1, tool_calls={"case.search": 2})}))
    drive(pg, sc, layers)
    from reqagent.orchestrator.usage import case_usage

    u = case_usage(pg, CASE)
    assert (u["llm_calls"], u["loops"], u["tool_calls"]["case.search"]) == (5 + 1, 5, 10)  # 5 agent attempts + consolidation


# B14: a hung layer call never stops the process from exiting
def test_hung_layer_call_does_not_block_process_exit():
    code = ("from reqagent.orchestrator.graph import _timed, DeadlineMissed\n"
            "import time, datetime as dt\n"
            "now=lambda: dt.datetime.now(dt.timezone.utc)\n"
            "try:\n    _timed(lambda c: time.sleep(30), None, now()+dt.timedelta(seconds=0.2), now)\n"
            "except DeadlineMissed:\n    print('missed')\n")
    started = time.time()
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20, cwd=Path(__file__).resolve().parents[2])
    assert out.stdout.strip() == "missed" and time.time() - started < 5


# B15: the same message redelivered after a crash past intake carries the case on
def test_same_message_redelivered_after_a_crash_past_intake_continues(pg):
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    _wrap(layers.context, "run", lambda real, cmd: (_ for _ in ()).throw(ProcessKilled("killed")) if not layers.received else real(cmd))
    _, layers, runner = start(pg, sc, layers)
    env = package_event(sc, sc.packages[0])
    with pytest.raises(ProcessKilled):
        runner.submit(env)
    layers.received.append("marker")  # the next context.run answers
    runner.submit(env)
    assert runner.pending(CASE)["kind"] == "review"


# B16: a failed attempt's span says so
def _span_exporter():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


def test_failed_agent_attempt_spans(pg):
    exporter = _span_exporter()
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents[LIVE1] = "failed:tool_error"
    drive(pg, sc)
    spans = [s for s in exporter.get_finished_spans() if s.name == "orchestrator.agent_run" and s.attributes.get("task_id") == LIVE1]
    assert [(s.attributes["status"], s.attributes.get("reason_code")) for s in spans] == [("failed", "tool_error")] * 3


# the closed path, arrows 29-32
def test_closed_path_publishes_closed_and_archives_closed(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    _, layers, _ = drive(pg, sc)
    pub = sent(layers, m.PublishRequest)[-1]
    assert pub.mode == "closed" and {d.version for d in pub.documents} == {"final"}
    assert sent(layers, m.ArchiveWrite)[0].final_status == "closed" and rec.get_case(pg, CASE)["state"] == "closed"


# review 3 probe p14: a malformed task body from the context layer is a task failure, not a crash
def test_malformed_task_body_is_a_task_failure(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.context, "agent_task", lambda real, case, task: real(case, task).model_dump() | {"reply_schema": None}
          if task == PAST else real(case, task))  # a layer handing back a raw, invalid body
    drive(pg, "approve_round1", layers)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[PAST]
    assert (t["state"], t["reason_code"]) == ("failed", "invalid_reply") and rec.get_case(pg, CASE)["state"] == "done"


# review 3 probe p05: fetching a task body is one call, bounded by one call timeout
def test_task_body_fetch_bounded_by_one_call_timeout(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    _wrap(layers.context, "agent_task", lambda real, case, task: (time.sleep(30) if task == LIVE1 else None, real(case, task))[1])
    started = time.time()
    drive(pg, "approve_round1", layers, config_with(tool_timeout_seconds=0.5))
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["reason_code"]) == ("failed", "internal_error")
    assert time.time() - started < 3  # three attempts of one 0.5 s call each, not three of the full retry budget
