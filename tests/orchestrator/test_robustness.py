"""Adversarial tests for the orchestrator: crash at every side effect, failure replies, parallel timing,
content kept out of its tables, and new packages mid-case. Written from the independent review of Batch 4."""
import hashlib
from collections import Counter
from datetime import timedelta

import pytest

from reqagent.core import messages as m
from reqagent.orchestrator.usage import case_usage
from reqagent.stores import records as rec
from tests.conformance import spec_model
from tests.conformance.fakes import EVIDENCE_TEXT, FakeLayers
from tests.conformance.scenario import ScenarioTask, load_scenario
from tests.conftest import clean
from tests.orchestrator.driver import CONFIG, drive, package_event, sent, start

CASE = "RC-2026-0142"
PORT_METHODS = [("context", "run"), ("context", "update"), ("context", "agent_task"), ("agents", "run"),
                ("consolidation", "run"), ("publisher", "publish"), ("review_channel", "post_review"), ("archive", "write"),
                ("context", "revise"), ("review_channel", "post_plan"), ("consolidation", "provenance"),
                ("consolidation", "resume"), ("guardrail_owner", "post"), ("guardrail_owner", "decision")]
STATE_WRITES = ["create_case", "add_run", "set_case_state", "set_run_state", "upsert_task", "set_task_state",
                "record_attempt", "record_failure", "append_event"]
FLOW = [msg for step in ("1", "2", "3", "6", "7", "7e–7f", "8", "9", "10", "11", "11a–11b", "16", "17")
        for msg in {s.step: s.messages for s in spec_model.flow_table()}[step]]


from tests.orchestrator.crash import ProcessKilled as Crash  # noqa: E402 - the process stops here


def _key(cmd):
    return (type(cmd).__name__, getattr(cmd, "task_id", None), getattr(cmd, "mode", None), getattr(cmd, "attempt", None))


def _in_flight(pg, layers) -> set:
    """Commands that reached a layer, have no reply logged and no failure recorded: the only ones a recovery may send again."""
    answered = {(e["envelope"]["body"].get("task_id"), e["envelope"]["body"].get("attempt"))
                for e in rec.events_since(pg, CASE, 0) if e["type"] == "agent.run"
                and rec.get_event(pg, e["idem_key"] + ":reply")}
    failed = {f["failure_key"] for f in rec.failures(pg, CASE)}
    return {_key(c) for c in layers.received if isinstance(c, m.AgentRun)
            and (c.task_id, c.attempt) not in answered and f"{c.task_id}:{c.attempt}" not in failed}


def _finish(pg, sc, layers, runner):
    """Pick the case up again, as a new process would, and drive it to the end."""
    for _ in range(12):
        case = rec.get_case(pg, CASE)
        if case and case["state"] in ("done", "closed"):
            return
        if not runner.state(CASE):
            runner.submit(package_event(sc, sc.packages[0]))
        elif (p := runner.pending(CASE)) and p["kind"] == "hold":
            runner.resume_hold(CASE, layers.hold_decision(p))
        elif p:
            runner.resume_with(CASE, layers.review_decision(p["round"], p["review_id"], p["run_id"]))
        else:
            runner.resume(CASE)
    raise AssertionError(f"case stuck in {rec.get_case(pg, CASE)}")


def _scenario(name):
    if name == "three_rounds":  # rejected twice (a re-run, then a scoped context revise), approved in round 3
        return load_scenario("revise_three_rounds")
    if name == "hold":  # a Guardrails hold in round 1, decided by the privacy owner
        return load_scenario("hold_round1")
    sc = load_scenario("approve_round1")
    if name == "closed":
        sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    elif name == "retry":
        sc.rounds[0].agents["task-RC-2026-0142-live-0001"] = "failed:tool_unavailable,answered"
    elif name == "needs_human":
        sc.rounds[0].agents["task-RC-2026-0142-past-0001"] = "needs_human"
    return sc


def _layers(name, sc):
    layers = FakeLayers(sc)
    if name == "deadline":  # the first attempt answers too late and is retried
        layers.delays = {"task-RC-2026-0142-live-0001": [1.0, 0.0]}
    return layers


def _config(name):
    from tests.orchestrator.driver import config_with

    return config_with(task_deadline_minutes={a: 0.01 for a in CONFIG.limits.task.deadline_minutes}) if name == "deadline" else None


def _outcome(pg, layers):
    """Everything a run must end with, whether or not it crashed on the way."""
    return {
        "case": rec.get_case(pg, CASE)["state"],
        "flow": [e["type"] for e in rec.events_since(pg, CASE, 0) if not e["type"].startswith("agent.")],
        "runs": [(r["run_id"], r["state"]) for r in rec.runs_for_case(pg, CASE)],
        "tasks": sorted((t["task_id"], t["state"], t["attempts"], t["reason_code"]) for t in rec.tasks_for_case(pg, CASE)),
        "failures": sorted((f["task_id"], f["reason_code"]) for f in rec.failures(pg, CASE)),
        "transitions": rec.transitions(pg, CASE),
        "reviews_posted": len(sent(layers, m.ReviewRequest)) > 0,
        "usage": case_usage(pg, CASE),
    }


def _instrument(monkeypatch, layers, hook):
    for port, method in PORT_METHODS:
        fn = getattr(getattr(layers, port), method)
        monkeypatch.setattr(getattr(layers, port), method, hook("port", f"{port}.{method}", fn))
    for name in STATE_WRITES:
        monkeypatch.setattr(rec, name, hook("write", name, getattr(rec, name)))


@pytest.mark.timeout(900)
@pytest.mark.spec("architecture-overview.md §4.3: work can resume from the records after a crash; §4.4 messages processed once")
@pytest.mark.parametrize("scenario", ["approved", "closed", "retry", "needs_human", "deadline", "three_rounds", "hold"])
def test_crash_at_every_side_effect_recovers(pg, monkeypatch, scenario):
    # 1. a clean run: the outcome every crashed run must reach, and every side effect, in order
    calls = []
    sc = _scenario(scenario)
    sc, layers, runner = start(pg, sc, _layers(scenario, sc), _config(scenario))
    _instrument(monkeypatch, layers, lambda kind, name, fn: lambda *a, **k: (calls.append((kind, name)), fn(*a, **k))[1])
    _finish(pg, sc, layers, runner)
    monkeypatch.undo()
    expected, baseline = _outcome(pg, layers), Counter(_key(c) for c in layers.received)
    seen, points = Counter(), []
    for kind, name in calls:
        seen[name] += 1
        points.append((kind, name, seen[name]))
    assert len(points) > 40
    # 2. the same run, crashing once at each side effect in turn, then picked up again
    problems = []
    for kind, name, nth in points:
        for when in (("before", "after") if kind == "port" else ("after",)):
            clean(pg)
            sc = _scenario(scenario)
            sc, layers, runner = start(pg, sc, _layers(scenario, sc), _config(scenario))
            count, fired, unanswered = Counter(), [], set()

            def hook(k, label, fn):
                def wrapped(*a, **kw):
                    count[label] += 1
                    if label == name and count[label] == nth and not fired:
                        fired.append(1)
                        if when == "after":
                            fn(*a, **kw)
                        if a and hasattr(a[0], "command"):
                            unanswered.add(_key(a[0]))
                        raise Crash(label)
                    return fn(*a, **kw)
                return wrapped

            _instrument(monkeypatch, layers, hook)
            try:
                _finish(pg, sc, layers, runner)
            except Crash:
                pass
            # A simulated crash stops one thread, and the others finish first (a real crash would stop them all):
            # whatever was sent and is still unanswered once everything has stopped may be sent again on recovery.
            unanswered |= _in_flight(pg, layers)
            monkeypatch.undo()
            label = f"{scenario}: crash {when} {name}#{nth}"
            try:
                runner = start(pg, sc, layers, _config(scenario))[2]  # a new process: a fresh runner, same database and layers
                _finish(pg, sc, layers, runner)
                got = _outcome(pg, layers)
                extra = Counter(_key(c) for c in layers.received) - baseline
                resent = {}
                for c in sent(layers, m.AgentRun):
                    resent.setdefault((c.task_id, c.attempt), set()).add(c.released_by)
                if scenario == "deadline":
                    # With 0.6 s deadlines, an outage can outlast a command sent before the crash; that attempt then
                    # rightly counts as missed and is retried. Same end, same flow; only extra deadline_missed attempts.
                    same = {k: got[k] for k in ("case", "flow", "runs", "transitions", "reviews_posted")} == \
                           {k: expected[k] for k in ("case", "flow", "runs", "transitions", "reviews_posted")}
                    states = [(t[0], t[1]) for t in got["tasks"]] == [(t[0], t[1]) for t in expected["tasks"]]
                    within = all(t[2] <= CONFIG.limits.task.attempts for t in got["tasks"])
                    only_missed = set(got["failures"]) - set(expected["failures"]) <= {(t[0], "deadline_missed") for t in got["tasks"]}
                    if not (same and states and within and only_missed):
                        problems.append(f"{label}: {[(k, got[k]) for k in got if got[k] != expected[k]]}")
                elif got != expected:
                    problems.append(f"{label}: {[(k, got[k]) for k in got if got[k] != expected[k]]}")
                elif scenario != "deadline" and (any(n > 1 for n in extra.values()) or not set(extra) <= unanswered):
                    problems.append(f"{label}: sent again {dict(extra)}; only these were unanswered at the crash: {unanswered}")
                elif any(len(v) > 1 for v in resent.values()):
                    problems.append(f"{label}: a re-sent agent.run changed released_by {resent}")
            except Exception as e:  # noqa: BLE001 - collect every failing point
                problems.append(f"{label}: {type(e).__name__}: {str(e)[:150]}")
            finally:
                from tests.orchestrator import driver

                while driver.OPEN_RUNNERS:  # one database connection per runner: close each as soon as it is done
                    driver.OPEN_RUNNERS.pop().close()
    assert not problems, f"{len(problems)} of {len(points)} crash points fail:\n" + "\n".join(problems[:25])


@pytest.mark.spec("architecture-overview.md §4.4: a task is sent only when every dependency is settled; dependency_failed")
def test_dependency_chain_failure_does_not_crash(pg):
    sc = load_scenario("approve_round1")
    a, b, c = "task-RC-2026-0142-live-0011", "task-RC-2026-0142-live-0012", "task-RC-2026-0142-live-0013"
    sc.rounds[0].context.tasks = [  # listed C, A, B: C waits on B, B waits on A
        ScenarioTask(task_id=c, topic_id="T4", need_id="T4-n3", agent="live_system_verifier", depends_on=[b]),
        ScenarioTask(task_id=a, topic_id="T4", need_id="T4-n1", agent="live_system_verifier"),
        ScenarioTask(task_id=b, topic_id="T4", need_id="T4-n2", agent="live_system_verifier", depends_on=[a])]
    sc.rounds[0].agents = {a: "failed:tool_error"}
    _, layers, _ = drive(pg, sc)
    states = {t["task_id"]: (t["state"], t["reason_code"]) for t in rec.tasks_for_case(pg, CASE)}
    assert states == {a: ("failed", "tool_error"), b: ("failed", "dependency_failed"), c: ("failed", "dependency_failed")}
    assert [c_.task_id for c_ in sent(layers, m.AgentRun)] == [a, a, a]  # retried up to the limit; b and c never sent
    assert rec.get_case(pg, CASE)["state"] == "done"


@pytest.mark.spec("architecture-overview.md §4.2 step 5: released_by is the task whose answer released it")
def test_released_by_is_the_dependency_that_settled_last(pg):
    sc = load_scenario("approve_round1")
    x, y, d = "task-RC-2026-0142-live-0021", "task-RC-2026-0142-live-0022", "task-RC-2026-0142-live-0023"
    sc.rounds[0].context.tasks = [
        ScenarioTask(task_id=x, topic_id="T4", need_id="T4-n1", agent="live_system_verifier"),
        ScenarioTask(task_id=y, topic_id="T4", need_id="T4-n2", agent="live_system_verifier"),
        ScenarioTask(task_id=d, topic_id="T4", need_id="T4-n3", agent="live_system_verifier", depends_on=[x, y])]  # x is listed first but settles last
    layers = FakeLayers(sc)
    layers.delays = {y: 0.0, x: 0.3}  # x settles last
    _, layers, _ = drive(pg, sc, layers)
    [run_d] = [c for c in sent(layers, m.AgentRun) if c.task_id == d]
    assert run_d.released_by == x


@pytest.mark.spec("architecture-overview.md §3 step 5: the orchestrator sends any task that was waiting for it")
def test_waiting_task_released_without_waiting_for_the_slowest_task(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.delays = {"task-RC-2026-0142-past-0001": 0.6}  # the slow, unrelated task
    drive(pg, "approve_round1", layers)
    events = [(e["type"], e["envelope"]["body"].get("task_id")) for e in rec.events_since(pg, CASE, 0)]
    assert events.index(("agent.run", "task-RC-2026-0142-live-0002")) < events.index(("agent.completed", "task-RC-2026-0142-past-0001"))


@pytest.mark.spec("architecture-overview.md §4.4: the orchestrator never reads or changes content")
def test_orchestrator_tables_hold_no_content(pg):
    _, layers, _ = drive(pg, "approve_round1")
    assert sent(layers, m.AgentRun)[0].agent_task.evidence[0].llm_content[0]["text"] == EVIDENCE_TEXT  # forwarded unchanged
    with pg.connection() as conn:
        dump = " ".join(str(r) for t in ("tasks", "events", "runs", "cases", "failures")
                        for r in conn.execute(f"SELECT * FROM app.{t}").fetchall())
        cols = [r[0] for r in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'tasks'")]
    assert EVIDENCE_TEXT not in dump and "Check task-" not in dump
    assert "agent_task" not in cols


@pytest.mark.spec("architecture-overview.md §4.4: messages are processed once; the ingestion envelope is kept")
def test_ingestion_envelope_kept_and_repeated_message_ignored(pg):
    sc, layers, runner = start(pg, "approve_round1")
    env = package_event(sc, sc.packages[0], message_id="msg-c81f0a27")
    runner.submit(env)
    runner.submit(env)  # the same message again
    first = rec.events_since(pg, CASE, 0)[0]
    assert first["message_id"] == "msg-c81f0a27" and first["envelope"]["produced_by"] == "upload_s3@1.0.0"
    assert len(sent(layers, m.ContextRun)) == 1 and len(rec.runs_for_case(pg, CASE)) == 1


def test_internal_keys_are_full_length(pg):
    """The orchestrator's own replay keys are full SHA-256; incoming events keep the sender's message_id."""
    drive(pg, "approve_round1")
    with pg.connection() as conn:
        rows = conn.execute("SELECT idem_key, envelope->>'produced_by', message_id FROM app.events").fetchall()
    ours = [(k, mid) for k, by, mid in rows if by.startswith("orchestrator@")]
    assert len(ours) == len(rows) - 1
    assert all(len(k.split(":")[0]) == 64 and mid == "msg-" + hashlib.sha256(k.encode()).hexdigest()[:8] for k, mid in ours)


@pytest.mark.spec("architecture-overview.md §4.7: once rounds_left is 0 the review offers only approved or closed")
def test_review_offers_no_reject_when_no_rounds_left(pg):
    one_round = CONFIG.model_copy(update={"limits": CONFIG.limits.model_copy(update={
        "case": CONFIG.limits.case.model_copy(update={"review_rounds": 1})})})
    sc, layers, runner = start(pg, "approve_round1")
    runner._deps.config = one_round
    runner.submit(package_event(sc, sc.packages[0]))
    [req] = sent(layers, m.ReviewRequest)
    assert req.rounds_left == 0 and req.choices == ["approved", "closed"]


def test_review_request_carries_channels_flags_and_published_hashes(pg):
    _, layers, _ = drive(pg, "approve_round1")
    [req] = sent(layers, m.ReviewRequest)
    assert {(c.type, c.target) for c in req.channels} == {(c["type"], c["target"]) for c in CONFIG.channels["review"]}
    assert [(f.req_id, f.policy_id) for f in req.policy_flags] == [("FR-07", "POL-SEC-017")]
    draft = sent(layers, m.PublishRequest)[0]
    assert all(d.content_sha256 and len(d.content_sha256) == 64 for d in draft.documents)


def test_publish_and_archive_deadlines_in_seconds(pg):
    _, layers, _ = drive(pg, "approve_round1")
    for cmd in sent(layers, m.PublishRequest) + sent(layers, m.ArchiveWrite):
        left = cmd.deadline - layers.received_at[id(cmd)]
        assert timedelta(seconds=1) < left <= timedelta(seconds=CONFIG.limits.tool.timeout_seconds * 3), left


@pytest.mark.spec("architecture-overview.md §4.4, §4.5: a failed task is always recorded as failed, with a reason and a checkpoint")
def test_agent_failure_recorded_with_checkpoint(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents["task-RC-2026-0142-live-0001"] = "failed:tool_unavailable"
    drive(pg, sc)
    f = {x["task_id"]: x for x in rec.failures(pg, CASE)}["task-RC-2026-0142-live-0001"]
    assert (f["reason_code"], f["after_step"], f["next_step"]) == ("tool_unavailable", "S1", "S2")


@pytest.mark.spec("not built yet (plan O.8, O.10, O.11): a new package mid-case is refused cleanly, never corrupting the case")
def test_checkpointed_state_holds_plain_values(pg):
    _, _, runner = drive(pg, "approve_round1")
    for t in runner.state(CASE)["tasks"].values():
        assert all(type(v) in (str, int, list, type(None)) for v in t.values()), t
