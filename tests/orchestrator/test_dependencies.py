"""Dependencies and fan-out, arrows 4-8 (plan Task O.5; architecture-overview.md §4.3, §4.4)."""
import pytest

from reqagent.core import messages as m
from reqagent.stores import records as rec
from tests.conformance.scenario import ScenarioTask, load_scenario
from tests.orchestrator.driver import drive, sent

CASE, RUN1 = "RC-2026-0142", "run-RC-2026-0142-01"
RESEARCH, LIVE2 = "task-RC-2026-0142-research-0001", "task-RC-2026-0142-live-0002"


def _variant(**agents):
    sc = load_scenario("approve_round1")
    sc.rounds[0].agents.update(agents)
    return sc


def _tasks(pg):
    return {t["task_id"]: t for t in rec.tasks_for_case(pg, CASE)}


@pytest.mark.spec("arrow 8")
def test_a08_waiting_task_released_when_dependency_settles(pg):
    _, layers, _ = drive(pg, "approve_round1")
    runs = sent(layers, m.AgentRun)
    order = [c.task_id for c in runs]
    assert order.index(LIVE2) == 3  # sent after the first three
    assert runs[3].released_by == RESEARCH


@pytest.mark.spec("architecture-overview.md §4.4: a failed dependency means the task is never sent, dependency_failed")
def test_failed_dependency_marks_dependent_failed(pg):
    _, layers, _ = drive(pg, _variant(**{RESEARCH: "failed:tool_unavailable"}))
    assert LIVE2 not in {c.task_id for c in sent(layers, m.AgentRun)}
    t = _tasks(pg)
    assert (t[LIVE2]["state"], t[LIVE2]["reason_code"]) == ("failed", "dependency_failed")
    assert {f["task_id"]: f["reason_code"] for f in rec.failures(pg, CASE)}[LIVE2] == "dependency_failed"
    [cons] = sent(layers, m.ConsolidationRun)
    assert {f.task_id: f.reason for f in cons.failed_tasks} == {RESEARCH: "tool_unavailable", LIVE2: "dependency_failed"}


@pytest.mark.spec("architecture-overview.md §4.4: depends_on naming a missing task is refused at step 3")
def test_missing_dependency_refused_at_step_3_run_failed(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].context.tasks.append(ScenarioTask(task_id="task-RC-2026-0142-live-0009", topic_id="T4", need_id="T4-n9",
                                                   agent="live_system_verifier", depends_on=["task-RC-2026-0142-nope-0001"]))
    _, layers, runner = drive(pg, sc)
    assert rec.get_run(pg, RUN1)["state"] == "failed" and not sent(layers, m.AgentRun)
    assert rec.failures(pg, CASE)[0]["reason_code"] == "invalid_reply"
    assert runner.state(CASE)["status"] == "failed"


@pytest.mark.spec("architecture-overview.md §4.4: depends_on forming a loop is refused at step 3")
def test_dependency_loop_refused_at_step_3_run_failed(pg):
    _, layers, _ = drive(pg, "depends_on_loop")
    assert rec.get_run(pg, RUN1)["state"] == "failed" and not sent(layers, m.AgentRun)
    assert "loop" in rec.failures(pg, CASE)[0]["detail"]


@pytest.mark.spec("architecture-overview.md §4.4: not_found is an answer, not a failure")
def test_not_found_is_settled_not_failed(pg):
    _, layers, _ = drive(pg, "approve_round1")
    [cons] = sent(layers, m.ConsolidationRun)
    assert "task-RC-2026-0142-past-0001" in {t.task_id for t in cons.tasks} and not cons.failed_tasks


@pytest.mark.spec("architecture-overview.md §4.3: needs_human adds the task's ID to the open questions")
def test_needs_human_adds_open_question_id(pg):
    _, layers, _ = drive(pg, _variant(**{"task-RC-2026-0142-past-0001": "needs_human"}))
    [cons] = sent(layers, m.ConsolidationRun)
    assert cons.open_questions == ["T11-n1", "task-RC-2026-0142-past-0001"]


@pytest.mark.spec("architecture-overview.md §4.3: context.completed with no tasks goes to tasks_closed")
def test_context_completed_with_no_tasks_goes_to_tasks_closed(pg):
    sc = load_scenario("approve_round1")
    sc.rounds[0].context.tasks.clear()
    _, layers, _ = drive(pg, sc)
    assert rec.transitions(pg, RUN1) == [(None, "context_running"), ("context_running", "tasks_closed")]
    assert sent(layers, m.ConsolidationRun) and not sent(layers, m.AgentRun)
