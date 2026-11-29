"""Limits and budgets held by the orchestrator (architecture-overview.md §4.7; plan O.12)."""
import pytest

from reqagent.core import messages as m
from reqagent.stores import records as rec
from tests.orchestrator.driver import CONFIG, config_with, drive, sent

pytestmark = pytest.mark.spec("architecture-overview.md §4.7")
CASE = "RC-2026-0142"
T = "task-RC-2026-0142-"


def _tasks(pg):
    return {t["task_id"]: (t["state"], t["reason_code"]) for t in rec.tasks_for_case(pg, CASE)}


def test_case_model_call_budget_stops_new_tasks_and_the_review_lists_them(pg):
    """Each fake agent reply uses one model call. With a budget of 1, the three ready tasks start together; once
    research-0001 has reported its call the budget is spent, so live-0002, which it releases, never starts. The case
    still goes to review, with it listed."""
    _, layers, _ = drive(pg, "approve_round1", config=config_with(case_model_calls=1))
    assert f"{T}live-0002" not in {c.task_id for c in sent(layers, m.AgentRun)}
    assert _tasks(pg)[f"{T}live-0002"] == ("failed", "limit_reached")
    [review] = sent(layers, m.ReviewRequest)
    assert (f"{T}live-0002", "limit_reached") in [(f.task_id, str(f.reason)) for f in review.failed_tasks]


def test_case_tool_call_budget_has_the_same_outcome(pg):
    from tests.conformance.fakes import FakeLayers
    from tests.conformance.scenario import load_scenario

    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.agents.run
    layers.agents.run = lambda cmd: real(cmd).model_copy(update={"usage": m.Usage(llm_calls=0, tool_calls={"ticket_system.get_issue": 2})})
    drive(pg, "approve_round1", layers, config=config_with(case_tool_calls=2))
    assert _tasks(pg)[f"{T}live-0002"] == ("failed", "limit_reached")


def test_tasks_over_the_round_limit_are_not_sent(pg):
    _, layers, _ = drive(pg, "approve_round1", config=config_with(round_tasks=2))
    sent_ids = {c.task_id for c in sent(layers, m.AgentRun)}
    limited = {k for k, v in _tasks(pg).items() if v == ("failed", "limit_reached")}
    assert len(sent_ids) == 2 and limited and not (limited & sent_ids)


def test_limits_in_agent_run_are_never_larger_than_what_is_left(pg):
    _, layers, _ = drive(pg, "approve_round1", config=config_with(case_model_calls=2))
    for c in sent(layers, m.AgentRun):
        assert c.limits.llm_calls <= min(CONFIG.limits.agent.model_calls[c.agent], 2)
