"""States, reason codes and shared value lists (plan Task 1.3), as named in architecture-overview.md."""
from pathlib import Path

import yaml

from reqagent.core.enums import (ALLOWED_CASE, ALLOWED_RUN, CaseState, FeedbackType, ReasonCode, RunState,
                                 SpanStatus, StoppingClass, TaskState, is_closed)

ROOT = Path(__file__).resolve().parents[2]


def test_run_and_case_states_exactly_as_master_4_3():
    assert [s.value for s in RunState] == ["context_running", "agents_running", "tasks_closed", "failed"]
    assert [s.value for s in CaseState] == ["collecting", "consolidating", "held", "publishing_draft", "awaiting_review",
                                            "revising", "closing", "updating_context", "publishing_final", "archiving",
                                            "done", "closed", "failed"]


def test_settled_states():
    assert {s for s in TaskState if s.settled} == {TaskState.answered, TaskState.not_found, TaskState.needs_human}


def test_closed_means_settled_or_failed_without_retries():
    assert is_closed(TaskState.not_found, retries_left=2)
    assert is_closed(TaskState.failed, retries_left=0)
    assert not is_closed(TaskState.failed, retries_left=1)
    assert not is_closed(TaskState.sent, retries_left=0)


def test_reason_codes_complete():
    assert [r.value for r in ReasonCode] == ["deadline_missed", "tool_unavailable", "tool_error", "invalid_reply",
                                             "guardrail_blocked", "dependency_failed", "limit_reached", "internal_error"]


def test_transitions_follow_master_tables():
    # a few rows from the master's run and case state tables
    assert RunState.agents_running in ALLOWED_RUN[RunState.context_running]
    assert RunState.tasks_closed in ALLOWED_RUN[RunState.context_running]  # context.completed with no tasks
    assert CaseState.collecting in ALLOWED_CASE[CaseState.awaiting_review]  # a new package supersedes the review
    assert {CaseState.done, CaseState.closed} == ALLOWED_CASE[CaseState.archiving]
    assert CaseState.collecting in ALLOWED_CASE[CaseState.closed]  # a person reopens it, as a new version
    assert ALLOWED_RUN[RunState.tasks_closed] == set()  # the case record takes over
    every = set(ALLOWED_CASE) | {s for nxt in ALLOWED_CASE.values() for s in nxt}
    assert every == set(CaseState)


def test_span_status_one_enum_for_all_spans():  # plan decision D5
    assert {s.value for s in SpanStatus} == {"ok", "not_found", "failed", "cancelled", "skipped", "repeated"}


def test_value_lists_match_configuration():
    assert {f.value for f in FeedbackType} == set(yaml.safe_load((ROOT / "config/feedback_types.yaml").read_text()))
    assert {c.value for c in StoppingClass} == set(yaml.safe_load((ROOT / "config/stopping_classes.yaml").read_text()))
