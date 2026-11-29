"""Run, case and task records, the event log and step records (plan Task 3.3; architecture-overview.md §4.3–§4.5)."""
import threading

import pytest

from reqagent.core.enums import CaseState, ReasonCode, RunState, TaskState
from reqagent.stores import records as rec

CASE, RUN, TASK = "RC-2026-0142", "run-RC-2026-0142-01", "task-RC-2026-0142-live-0001"


def _setup(pg):
    rec.create_case(pg, CASE, trace_id="tr-4f1c2a9e")
    rec.add_run(pg, RUN, CASE, round_=1, started_by="package.ingested", package_id="pkg-2026-10-15-0007")


def test_new_case_and_run_start_in_spec_states(pg):
    _setup(pg)
    assert rec.get_case(pg, CASE)["state"] == CaseState.collecting
    assert rec.get_run(pg, RUN)["state"] == RunState.context_running


def test_illegal_transition_raises(pg):
    _setup(pg)
    rec.set_run_state(pg, RUN, RunState.agents_running)
    with pytest.raises(rec.IllegalTransition):
        rec.set_run_state(pg, RUN, RunState.context_running)
    with pytest.raises(rec.IllegalTransition):
        rec.set_case_state(pg, CASE, CaseState.done)


def test_attempts_recorded_on_the_orchestrators_task_record(pg):  # D13
    _setup(pg)
    rec.upsert_task(pg, TASK, RUN, CASE, agent="live_system_verifier", depends_on=[], state=TaskState.ready)
    rec.record_attempt(pg, TASK, 1)
    rec.record_attempt(pg, TASK, 1)  # the same attempt written again: no change
    assert rec.get_task(pg, TASK)["attempts"] == 1
    rec.record_attempt(pg, TASK, 2)
    t = rec.get_task(pg, TASK)
    assert t["attempts"] == 2 and t["state"] == TaskState.sent and t["sent_at"] is not None


def test_checkpoint_has_key_after_next(pg):
    _setup(pg)
    rec.upsert_task(pg, TASK, RUN, CASE, agent="live_system_verifier", depends_on=[], state=TaskState.sent)
    rec.record_failure(pg, CASE, RUN, TASK, step="agents", reason=ReasonCode.tool_unavailable, detail="no reply",
                       checkpoint={"key": "case/RC-2026-0142/checkpoints/task-RC-2026-0142-live-0001/1-S1.json",
                                   "after_step": "S1", "next_step": "S2"})
    f = rec.failures(pg, CASE)[0]
    assert (f["reason_code"], f["after_step"], f["next_step"]) == ("tool_unavailable", "S1", "S2")
    assert rec.get_task(pg, TASK)["state"] == TaskState.failed


def test_events_ordered_and_resumable(pg):
    _setup(pg)
    seqs = [rec.append_event(pg, CASE, f"msg-0000000{i}", "context.run", {"i": i}) for i in range(3)]
    assert seqs == sorted(seqs)
    later = rec.events_since(pg, CASE, after_seq=seqs[0])
    assert [e["envelope"]["i"] for e in later] == [1, 2]


def test_repeated_message_id_ignored(pg):  # §4.4: messages are processed once
    _setup(pg)
    assert rec.append_event(pg, CASE, "msg-aaaaaaaa", "agent.completed", {}) is not None
    assert rec.append_event(pg, CASE, "msg-aaaaaaaa", "agent.completed", {}) is None
    assert len(rec.events_since(pg, CASE, 0)) == 1


def test_notify_on_event_insert(pg):
    from tests.conftest import TEST_DB

    _setup(pg)
    got = []
    ready = threading.Event()

    def listen():
        for case, seq in rec.listen_events(TEST_DB, ready=ready, limit=1):
            got.append((case, seq))

    t = threading.Thread(target=listen)
    t.start()
    ready.wait(5)
    seq = rec.append_event(pg, CASE, "msg-bbbbbbbb", "context.run", {})
    t.join(5)
    assert got == [(CASE, seq)]


def test_step_records_hold_content(pg):
    _setup(pg)
    sid = rec.record_step(pg, CASE, RUN, 1, "context.case_loader", input_={"parts": 4}, output={"text": "We need blocking"},
                          checks=[{"check": "coverage", "passed": True}], status="ok")
    step = rec.get_step(pg, sid)
    assert step["output"]["text"] == "We need blocking" and step["component"] == "context.case_loader"
    assert [s["step_io_id"] for s in rec.steps_for_case(pg, CASE)] == [sid]
