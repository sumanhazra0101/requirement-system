"""States, reason codes and value lists shared across layers (architecture-overview.md §4.3–§4.5, §5.5)."""
from enum import StrEnum


class RunState(StrEnum):
    context_running = "context_running"
    agents_running = "agents_running"
    tasks_closed = "tasks_closed"
    failed = "failed"


class CaseState(StrEnum):
    collecting = "collecting"
    consolidating = "consolidating"
    held = "held"
    publishing_draft = "publishing_draft"
    awaiting_review = "awaiting_review"
    revising = "revising"
    closing = "closing"
    updating_context = "updating_context"
    publishing_final = "publishing_final"
    archiving = "archiving"
    done = "done"
    closed = "closed"
    failed = "failed"


R, C = RunState, CaseState
# Which state may follow which, from the "Entered on / Left on" tables in architecture-overview.md §4.3.
ALLOWED_RUN: dict[RunState, set[RunState]] = {
    R.context_running: {R.agents_running, R.tasks_closed, R.failed},
    R.agents_running: {R.tasks_closed},
    R.tasks_closed: set(),  # the run's part is done; the case record takes over
    R.failed: {R.context_running},  # a person resumes it from the checkpoint
}
ALLOWED_CASE: dict[CaseState, set[CaseState]] = {
    C.collecting: {C.consolidating},
    C.consolidating: {C.held, C.publishing_draft, C.failed},
    C.held: {C.consolidating},
    C.publishing_draft: {C.awaiting_review},
    C.awaiting_review: {C.revising, C.closing, C.updating_context, C.collecting},  # collecting: a new package supersedes it
    C.revising: {C.consolidating},
    C.closing: {C.publishing_final, C.failed},
    C.updating_context: {C.publishing_final, C.failed},
    C.publishing_final: {C.archiving},
    C.archiving: {C.done, C.closed},
    C.done: {C.collecting},  # a new package: a new version
    C.closed: {C.collecting},  # a person reopens it, as a new version
    C.failed: {C.consolidating, C.updating_context},  # a person resumes it from the checkpoint
}


class TaskState(StrEnum):
    ready = "ready"
    waiting = "waiting"
    sent = "sent"
    answered = "answered"
    not_found = "not_found"  # an answer, not a failure
    needs_human = "needs_human"
    failed = "failed"

    @property
    def settled(self) -> bool:
        return self in (TaskState.answered, TaskState.not_found, TaskState.needs_human)


def is_closed(state: TaskState, retries_left: int) -> bool:
    """Closed = settled, or failed with its retries used up."""
    return state.settled or (state is TaskState.failed and retries_left == 0)


class ReasonCode(StrEnum):
    deadline_missed = "deadline_missed"
    tool_unavailable = "tool_unavailable"
    tool_error = "tool_error"
    invalid_reply = "invalid_reply"  # the reply failed the reply checks after one repair (D16)
    guardrail_blocked = "guardrail_blocked"  # any Guardrails stop, on input or output (D17)
    dependency_failed = "dependency_failed"
    limit_reached = "limit_reached"
    internal_error = "internal_error"


class Note(StrEnum):
    """Recorded on a task, but not failures."""
    agent_paused = "agent_paused"
    evidence_truncated = "evidence_truncated"


class SpanStatus(StrEnum):  # one list for every span (D5)
    ok = "ok"
    not_found = "not_found"
    failed = "failed"
    cancelled = "cancelled"
    skipped = "skipped"
    repeated = "repeated"


class PolicyResult(StrEnum):
    matches_policy = "matches_policy"
    does_not_match_policy = "does_not_match_policy"
    not_applicable = "not_applicable"


class MarkClass(StrEnum):
    """Marks only: the draft still goes to review (§5.5)."""
    does_not_match_policy = "does_not_match_policy"
    unverified = "unverified"
    policy_unchecked = "policy_unchecked"  # the Policy Agent's deadline was reached (D32)


class StoppingClass(StrEnum):
    """Guardrails findings that stop the draft for a person (§5.5)."""
    personal_data = "personal_data"
    insider_information = "insider_information"
    secrets = "secrets"
    injected_content = "injected_content"


class DocStatus(StrEnum):
    draft = "draft"
    approved = "approved"
    closed_not_approved = "closed_not_approved"  # D4
    superseded = "superseded"


class ReasoningMode(StrEnum):
    structured = "structured"
    internal = "internal"
    off = "off"


class FeedbackType(StrEnum):
    answer = "answer"
    edit = "edit"
    remove = "remove"
    accept_flag = "accept_flag"
    recheck = "recheck"
    missing_or_wrong = "missing_or_wrong"
    add = "add"
