"""Fixes from independent review 2, and deadlines and retries (plan Task O.13, pulled forward).
Every test here was written to fail on the code that review found the bug in."""
import threading
import time

import pytest

from tests.orchestrator.crash import ProcessKilled

from reqagent.core import messages as m
from reqagent.orchestrator import state
from reqagent.orchestrator.runner import AlreadyDecided
from reqagent.stores import records as rec
from tests.conformance.fakes import NOW, FakeLayers
from tests.conformance.scenario import ScenarioTask, load_scenario
from tests.orchestrator.driver import CONFIG, config_with, drive, package_event, sent, start

pytestmark = pytest.mark.timeout(60)
CASE = "RC-2026-0142"
LIVE1, LIVE2, RESEARCH, PAST = ("task-RC-2026-0142-live-0001", "task-RC-2026-0142-live-0002",
                                "task-RC-2026-0142-research-0001", "task-RC-2026-0142-past-0001")
FAST = {"task_deadline_minutes": {"precedent": 0.02, "live_system_verifier": 0.02, "external_research": 0.02, "policy": 0.02}}


def _failures(pg):
    return [(f["task_id"], f["reason_code"]) for f in rec.failures(pg, CASE)]


def _bad_replies(layers, make):
    """The agents port answers with `make(cmd)` instead of a proper reply."""
    real = layers.agents.run
    layers.agents.run = lambda cmd: make(cmd) if cmd.task_id == LIVE1 else real(cmd)


# --- 1, 2: replies are checked at the boundary; a bad one is a failure, never a hang ----------------------
@pytest.mark.spec("architecture-overview.md §4.3 task states; §4.5 invalid_reply")
@pytest.mark.parametrize("bad", ["ready", "waiting", "sent"])
def test_agent_reply_with_a_non_reply_status_is_invalid(pg, bad):
    layers = FakeLayers(load_scenario("approve_round1"))
    _bad_replies(layers, lambda cmd: m.AgentCompleted(event="agent.completed", run_id=cmd.run_id, case_id=cmd.case_id,
                                                      task_id=cmd.task_id, agent=cmd.agent, status=bad,
                                                      result_key=f"case/{cmd.case_id}/results/{cmd.task_id}.json",
                                                      usage=m.Usage(), finished_at=NOW))
    drive(pg, "approve_round1", layers)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["reason_code"], t["attempts"]) == ("failed", "invalid_reply", CONFIG.limits.task.attempts)
    assert rec.get_case(pg, CASE)["state"] == "done"


@pytest.mark.parametrize("change", [{"task_id": "task-RC-2026-0142-live-0099"}, {"result_key": None},
                                    {"case_id": "RC-2026-9999"}])
def test_agent_reply_that_does_not_fit_its_command_is_invalid(pg, change):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.agents.run
    _bad_replies(layers, lambda cmd: real(cmd).model_copy(update=change))
    drive(pg, "approve_round1", layers)
    assert (LIVE1, "invalid_reply") in _failures(pg)
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_unknown_agent_refused_at_step_3(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].context.tasks.append(ScenarioTask(task_id="task-RC-2026-0142-live-0009", topic_id="T4", need_id="T4-n9",
                                                   agent="live_system_verifier"))
    sc.rounds[0].context.tasks[-1].agent = "mystery_agent"
    layers = FakeLayers(sc)
    from tests.conformance import fakes
    fakes.REPLY_SCHEMA.setdefault("mystery_agent", "x")
    _, layers, runner = drive(pg, sc, layers)
    assert rec.get_run(pg, "run-RC-2026-0142-01")["state"] == "failed" and not sent(layers, m.AgentRun)
    assert "mystery_agent" in rec.failures(pg, CASE)[0]["detail"]


# --- 3: the duplicate check on incoming packages is per case ---------------------------------------------
def test_same_message_id_in_two_cases_both_processed(pg):
    from tests.orchestrator.test_runner import _other_case

    a, b = load_scenario("approve_round1"), _other_case("approve_round1", "RC-2026-0143")
    _, layers_a, runner = start(pg, a)
    runner.submit(package_event(a, a.packages[0], message_id="msg-0000cafe"))
    layers_b = FakeLayers(b)
    runner_b = start(pg, b, layers_b)[2]
    runner_b.submit(package_event(b, b.packages[0], message_id="msg-0000cafe"))
    assert sent(layers_a, m.ContextRun) and sent(layers_b, m.ContextRun)
    for case in (a.case_id, b.case_id):  # each case's log starts with its own package.ingested
        first = rec.events_since(pg, case, 0)[0]
        assert (first["type"], first["message_id"]) == ("package.ingested", "msg-0000cafe")


# --- 4: a re-sent command carries what was logged ---------------------------------------------------------
def test_released_by_kept_when_a_command_is_resent_after_a_crash(pg):
    """A command logged before a crash is re-sent with the values that were logged, not recomputed ones."""
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    real = layers.agents.run
    crashed = []

    def crash_on_live2(cmd):
        if cmd.task_id == LIVE2 and not crashed:
            crashed.append(cmd)
            raise ProcessKilled("process killed")
        return real(cmd)

    layers.agents.run = crash_on_live2
    _, layers, runner = start(pg, sc, layers)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    with pg.connection() as conn:  # make the logged value differ from what a recomputation would give
        conn.execute("""UPDATE app.events SET envelope = jsonb_set(envelope, '{body,released_by}', '"task-RC-2026-0142-past-0001"')
                        WHERE type = 'agent.run' AND envelope->'body'->>'task_id' = %s""", (LIVE2,))
    runner.resume(CASE)
    resent = [c.released_by for c in sent(layers, m.AgentRun) if c.task_id == LIVE2]
    assert crashed[0].released_by == RESEARCH and resent == [PAST]


# --- 5, 6, 7: one decision, the first, for the right case and round ------------------------------------------
def _open_review(pg):
    sc, layers, runner = start(pg, "approve_round1")
    runner.submit(package_event(sc, sc.packages[0]))
    return sc, layers, runner, runner.pending(CASE)


def test_two_decisions_at_once_one_wins(pg):
    sc, layers, runner, p = _open_review(pg)
    approve = layers.review_decision(1, p["review_id"], p["run_id"])
    close = approve.model_copy(update={"decision": "closed", "close_reason": "No longer needed.", "channel": "email"})
    errors = []

    def decide(dec):
        try:
            runner.resume_with(CASE, dec)
        except AlreadyDecided as e:
            errors.append(e)

    threads = [threading.Thread(target=decide, args=(d,)) for d in (approve, close)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert len(errors) == 1
    assert rec.get_case(pg, CASE)["state"] in ("done", "closed")


def test_after_a_crash_a_different_decision_is_refused(pg, monkeypatch):
    sc, layers, runner, p = _open_review(pg)
    approve = layers.review_decision(1, p["review_id"], p["run_id"])
    real_invoke = runner.graph.invoke
    monkeypatch.setattr(runner.graph, "invoke", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("process killed")))
    with pytest.raises(RuntimeError):
        runner.resume_with(CASE, approve)
    monkeypatch.setattr(runner.graph, "invoke", real_invoke)
    with pytest.raises(AlreadyDecided):
        runner.resume_with(CASE, approve.model_copy(update={"decision": "closed", "close_reason": "x y"}))
    runner.resume_with(CASE, approve)  # the same decision again (a retry) is fine
    assert rec.get_case(pg, CASE)["state"] == "done"


@pytest.mark.parametrize("change", [{"case_id": "RC-2026-9999"}, {"round": 7}, {"run_id": "run-RC-2026-0142-09"}])
def test_decision_for_another_case_round_or_run_refused(pg, change):
    sc, layers, runner, p = _open_review(pg)
    with pytest.raises(LookupError):
        runner.resume_with(CASE, layers.review_decision(1, p["review_id"], p["run_id"]).model_copy(update=change))
    assert runner.pending(CASE) == p


# --- 8: publish identity --------------------------------------------------------------------------------
def test_each_publish_has_its_own_identity(pg):
    _, layers, _ = drive(pg, "approve_round1")
    ids_ = [(d.doc_id, d.version, dest, c.mode) for c in sent(layers, m.PublishRequest) for d in c.documents for dest in c.destinations]
    assert len(ids_) == len(set(ids_)) == 4


# --- 9: deadlines and retries (O.13) --------------------------------------------------------------------------
@pytest.mark.spec("architecture-overview.md §4.4: no answer by the deadline counts as failed and is retried up to the limit")
def test_agent_deadline_missed_then_retried(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.delays = {LIVE1: [3.0, 0.0]}  # the first attempt hangs past its deadline; the second answers at once
    drive(pg, "approve_round1", layers, config_with(**FAST))
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["attempts"]) == ("answered", 2)
    assert (LIVE1, "deadline_missed") in _failures(pg)
    assert [c.attempt for c in sent(layers, m.AgentRun) if c.task_id == LIVE1] == [1, 2]


def test_failing_task_retried_up_to_the_limit_then_failed(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents[LIVE1] = "failed:tool_error"
    _, layers, _ = drive(pg, sc)
    assert [c.attempt for c in sent(layers, m.AgentRun) if c.task_id == LIVE1] == [1, 2, 3]
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["reason_code"], t["attempts"]) == ("failed", "tool_error", 3)
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_task_that_fails_once_then_answers(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents[LIVE1] = "failed:tool_unavailable,answered"
    drive(pg, sc)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["attempts"]) == ("answered", 2) and (LIVE1, "tool_unavailable") in _failures(pg)


def test_context_run_that_hangs_is_retried(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.context.run
    calls = []

    def hang_once(cmd):
        calls.append(cmd.attempt)
        if len(calls) == 1:
            time.sleep(3)
        return real(cmd)

    layers.context.run = hang_once
    drive(pg, "approve_round1", layers, config_with(thresholds_context_run_deadline_minutes=0.02))
    assert calls == [1, 2] and rec.get_case(pg, CASE)["state"] == "done"
    assert rec.failures(pg, CASE)[0]["reason_code"] == "deadline_missed"


def test_each_command_has_its_own_deadline(pg):
    _, layers, _ = drive(pg, "approve_round1")
    th = CONFIG.limits.thresholds
    for cmd, minutes in ((sent(layers, m.ConsolidationRun)[0], th.consolidation_deadline_minutes),
                         (sent(layers, m.ContextUpdate)[0], th.context_update_deadline_minutes),
                         (sent(layers, m.ContextRun)[0], th.context_run_deadline_minutes)):
        left = (cmd.deadline - layers.received_at[id(cmd)]).total_seconds() / 60
        assert abs(left - minutes) < 0.1, (type(cmd).__name__, left, minutes)


# --- 10: no content anywhere the orchestrator writes ------------------------------------------------------------
def test_no_reviewer_text_in_checkpoints_or_log(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].review.feedback = [{"feedback_id": "fb-r1-01", "type": "answer", "about": {"question_id": "T11-n1"},
                                     "comment": "Block for contractors too please."}]
    drive(pg, sc)
    closed = load_scenario("approve_round1")
    from tests.orchestrator.test_runner import _other_case
    closed = _other_case("approve_round1", "RC-2026-0160")
    closed.rounds[0].review.decision, closed.rounds[0].review.close_reason = "closed", "Customer paused the project."
    _, closed_layers, _ = drive(pg, closed)
    assert sent(closed_layers, m.ConsolidationFinalize)[0].reason == "Customer paused the project."  # forwarded unchanged
    with pg.connection() as conn:
        everything = " ".join(str(r) for t in ("checkpoints", "checkpoint_writes", "checkpoint_blobs")
                              for r in conn.execute(f"SELECT * FROM langgraph.{t}").fetchall())
        everything += " ".join(str(r) for t in ("events", "tasks", "failures") for r in conn.execute(f"SELECT * FROM app.{t}"))
    for text in ("Block for contractors", "Customer paused", "For us blocking"):
        assert text not in everything, text


def test_state_guard_rejects_content_key_names_but_not_values_with_spaces():
    with pytest.raises(state.ContentInState):
        state.check_update({"review": {"comment": "Customer paused the project."}})
    state.check_update({"review": {"review_id": "rev-RC-2026-0142-r1", "feedback_key": "case/RC-2026-0142/reviews/rev r1.json"}})


# --- smaller fixes ---------------------------------------------------------------------------------------------
def test_failed_tasks_carry_their_reasons(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents[PAST] = "failed:tool_error"
    _, layers, _ = drive(pg, sc)
    assert [(f.task_id, f.reason) for f in sent(layers, m.ConsolidationRun)[0].failed_tasks] == [(PAST, "tool_error")]
    assert [(f.task_id, f.reason) for f in sent(layers, m.ReviewRequest)[0].failed_tasks] == [(PAST, "tool_error")]


def test_awaiting_review_only_after_the_request_is_posted(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    seen = []
    real = layers.review_channel.post_review
    layers.review_channel.post_review = lambda cmd: (seen.append(rec.get_case(pg, CASE)["state"]), real(cmd))[1]
    drive(pg, "approve_round1", layers)
    assert seen == ["publishing_draft"]


def test_archive_key_kept(pg):
    _, _, runner = drive(pg, "approve_round1")
    assert runner.state(CASE)["archive_key"] == "archive/RC-2026-0142/"


def test_redelivery_after_a_crash_in_the_first_step_continues(pg, monkeypatch):
    sc, layers, runner = start(pg, "approve_round1")
    real = rec.add_run
    monkeypatch.setattr(rec, "add_run", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("process killed")))
    with pytest.raises(RuntimeError):
        runner.submit(package_event(sc, sc.packages[0]))
    monkeypatch.setattr(rec, "add_run", real)
    runner.submit(package_event(sc, sc.packages[0]))  # the ingestion layer delivers the same message again
    assert runner.pending(CASE)["kind"] == "review"


def test_publish_with_a_failed_destination_is_recorded_and_the_draft_still_reviewed(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.publisher.publish
    layers.publisher.publish = lambda cmd: real(cmd).model_copy(update={"failed": [{"destination": "document_repository"}]})
    sc, layers, runner = start(pg, "approve_round1", layers)
    runner.submit(package_event(sc, sc.packages[0]))
    assert {f["reason_code"] for f in rec.failures(pg, CASE)} == {"tool_error"}
    assert rec.get_case(pg, CASE)["state"] == "awaiting_review" and runner.pending(CASE)["kind"] == "review"


def test_usage_is_added_up(pg):
    drive(pg, "approve_round1")
    from reqagent.orchestrator.usage import case_usage

    assert case_usage(pg, CASE)["llm_calls"] == 4 + 1  # four agent replies and one consolidation, one call each


def test_command_and_reply_have_different_message_ids(pg):
    drive(pg, "approve_round1")
    with pg.connection() as conn:
        ids_ = [r[0] for r in conn.execute("SELECT message_id FROM app.events")]
    assert len(ids_) == len(set(ids_))


# --- review 2 probes P3 and P9: a layer's own error is a failure, never a crash of the orchestrator -------------
def test_context_layer_error_is_an_internal_error_failure_and_retried(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real, calls = layers.context.run, []
    layers.context.run = lambda cmd: (calls.append(cmd.attempt), (_ for _ in ()).throw(KeyError("bug in the layer")) if len(calls) < 3 else real(cmd))[1]
    drive(pg, "approve_round1", layers)
    assert calls == [1, 2, 3] and rec.get_case(pg, CASE)["state"] == "done"
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["internal_error", "internal_error"]


def test_context_layer_that_always_errors_fails_the_run_cleanly(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.context.run = lambda cmd: (_ for _ in ()).throw(KeyError("bug in the layer"))
    _, _, runner = drive(pg, "approve_round1", layers)
    assert rec.get_run(pg, "run-RC-2026-0142-01")["state"] == "failed" and runner.state(CASE)["status"] == "failed"


def test_agent_layer_error_is_a_task_failure(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.agents.run
    layers.agents.run = lambda cmd: (_ for _ in ()).throw(ValueError("bug")) if cmd.task_id == LIVE1 and cmd.attempt == 1 else real(cmd)
    drive(pg, "approve_round1", layers)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[LIVE1]
    assert (t["state"], t["attempts"]) == ("answered", 2) and (LIVE1, "internal_error") in _failures(pg)


def test_agent_task_body_missing_is_a_task_failure(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.context.agent_task
    layers.context.agent_task = lambda case, task: (_ for _ in ()).throw(KeyError(task)) if task == PAST else real(case, task)
    drive(pg, "approve_round1", layers)
    t = {x["task_id"]: x for x in rec.tasks_for_case(pg, CASE)}[PAST]
    assert (t["state"], t["reason_code"]) == ("failed", "internal_error") and rec.get_case(pg, CASE)["state"] == "done"


def test_finalize_refuses_a_decision_record_that_does_not_match(pg):
    from tests.orchestrator.test_runner import _other_case

    sc = _other_case("approve_round1", "RC-2026-0170")
    sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    layers = FakeLayers(sc)
    real = layers.review_channel.decision
    layers.review_channel.decision = lambda case, rid: real(case, rid).model_copy(update={"decision": "approved", "close_reason": None})
    drive(pg, sc, layers)
    assert rec.get_case(pg, "RC-2026-0170")["state"] == "failed"
    assert rec.failures(pg, "RC-2026-0170")[-1]["reason_code"] == "invalid_reply"


def test_only_a_package_envelope_may_sit_in_the_state():
    from reqagent.orchestrator import state

    good = {"body": {"event": "package.ingested", "case_id": "RC-1", "package_id": "pkg-2026-10-15-0007", "status": "complete",
                     "manifest_key": "s3://reqagent-packages/RC-1/pkg/manifest.json", "occurred_at": "2026-10-15T09:14:02Z"}}
    state.check_update({"incoming": good, "envelope": good})
    with pytest.raises(state.ContentInState):
        state.check_update({"incoming": {"body": {"comment": "free text"}}})
