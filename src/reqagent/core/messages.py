"""Every message and record the orchestrator sends, receives or keeps (architecture-overview.md §3, §4.2–§4.11).
Field names are the master document's own. Bodies the orchestrator only carries (agent_task) are typed but never read."""
from datetime import date, datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from reqagent.config.loader import Policy
from reqagent.core.envelope import Command, Strict
from reqagent.core.enums import CaseState, DocStatus, FeedbackType, MarkClass, ReasonCode, RunState, StoppingClass, TaskState
from reqagent.core.schema_registry import spec_schema

Kind = Literal["brd", "erd"]


# --- shared pieces -------------------------------------------------------------
class Output(Strict):
    kind: Kind
    key: str
    renditions: dict[Literal["md", "pdf"], str] | None = None
    content_sha256: str | None = None  # set by consolidation; the orchestrator passes it to the Publisher (§4.11)


class Published(Strict):
    kind: Kind
    version: int
    status: DocStatus
    url: str
    destination: str | None = None
    content_sha256: str | None = None


class Channel(Strict):
    type: str
    target: str


class Usage(Strict):
    llm_calls: int = 0
    loops: int = 0
    tool_calls: dict[str, int] = {}


class Limits(Strict):
    llm_calls: int
    loops: int
    tool_calls: dict[str, int]


class TaskRef(Strict):
    task_id: str
    status: TaskState
    result_key: str
    rerun_of: str | None = None


class FailedTask(Strict):
    """A task that failed, with its reason (architecture-overview.md §4.5: listed in failed_tasks with its reason)."""
    task_id: str
    reason: ReasonCode


class Checkpoint(Strict):
    key: str
    after_step: str
    next_step: str


# --- step 1: ingestion -> orchestrator -------------------------------------------
@spec_schema("reqagent.ingest.package_ingested/1.0", "architecture-overview.md §4.2 step 1")
class PackageIngested(Strict):
    event: Literal["package.ingested"]
    case_id: str
    package_id: str
    status: Literal["complete", "partial"]
    manifest_key: str
    occurred_at: datetime


@spec_schema("reqagent.ingest.package_rejected/1.0", "plan decision D9: a fully rejected package; audit only")
class PackageRejected(Strict):
    event: Literal["package.rejected"]
    case_id: str
    package_id: str
    rejection_report_key: str
    occurred_at: datetime


# --- steps 2-3, 10-11, 13: context layer -------------------------------------------
@spec_schema("reqagent.orch.context_run/1.0", "architecture-overview.md §4.2 step 2")
class ContextRun(Command):
    command: Literal["context.run"]
    run_id: str
    case_id: str
    event: PackageIngested


class EvidencePart(Strict):
    part_id: str
    role: Literal["evidence", "context"]
    llm_content: list[dict]


class TaskPolicy(Strict):
    policy_id: str
    version: str
    kind: str
    title: str
    statement: str
    check: dict


@spec_schema("reqagent.context.agent_task/1.0", "context-layer-spec.md C6; carried unchanged in agent.run")
class AgentTask(Strict):
    task_id: str
    dispatch_id: str
    topic_id: str
    depends_on: list[str]
    need: str
    agent: str
    inputs: dict
    evidence: list[EvidencePart]
    more_evidence: dict | None = None
    policies: list[TaskPolicy] = []  # always present, maybe empty (D14)
    tools: list[str]
    budget: dict[str, int]
    reply_schema: str


class DispatchTask(Strict):
    task_id: str
    topic_id: str
    need_id: str
    agent: str
    depends_on: list[str]
    status: Literal["ready", "waiting"]


class Dispatch(Strict):
    dispatch_id: str
    first_run: bool
    tasks: list[DispatchTask]
    open_question_ids: list[str]  # IDs only; the questions stay in case memory (D2)
    summary: dict[str, int]


@spec_schema("reqagent.context.context_completed/1.0", "architecture-overview.md §4.2 step 3")
class ContextCompleted(Strict):
    event: Literal["context.completed"]
    run_id: str
    case_id: str
    dispatch: Dispatch
    agent_tasks: list[AgentTask]


@spec_schema("reqagent.context.context_failed/1.0", "plan GAP-007")
class ContextFailed(Strict):
    event: Literal["context.failed"]
    run_id: str
    case_id: str
    reason: ReasonCode
    detail: str
    checkpoint: Checkpoint | None
    failed_at: datetime


class RevisionScope(Strict):
    topic_ids: list[str]
    req_ids: list[str]
    new_topic: bool


@spec_schema("reqagent.orch.context_revise/1.0", "context-layer-spec.md §7; architecture-overview.md §4.8 step 13")
class ContextRevise(Command):
    command: Literal["context.revise"]
    run_id: str
    case_id: str
    round: int
    revision_id: str
    action_id: str
    feedback_ids: list[str]
    feedback_key: str
    scope: RevisionScope
    # Every task ID the case already uses, the orchestrator's re-runs included, so new tasks never reuse one.
    # A prototype addition (the spec's example has no such field): it keeps the context layer out of the
    # orchestrator's records.
    task_ids_in_use: list[str] = []


@spec_schema("reqagent.orch.context_update/1.0", "architecture-overview.md §4.2 step 10")
class ContextUpdate(Command):
    command: Literal["context.update"]
    run_id: str
    case_id: str
    review_id: str
    approved_outputs: list[Output]
    task_results: list[str]
    feedback_keys: list[str]


@spec_schema("reqagent.context.context_updated/1.0", "architecture-overview.md §4.2 step 11")
class ContextUpdated(Strict):
    event: Literal["context.updated"]
    run_id: str
    case_id: str
    review_id: str
    updated: list[Literal["case_context", "past_data"]]
    finished_at: datetime


# --- steps 4-5: agents ----------------------------------------------------------------
@spec_schema("reqagent.orch.agent_run/1.0", "architecture-overview.md §4.2 step 4")
class AgentRun(Command):
    command: Literal["agent.run"]
    run_id: str
    case_id: str
    task_id: str
    agent: str
    released_by: str | None = None
    resume_from: str | None = None  # multi-agent spec §5.1: the checkpoint key on a retry or resume
    rerun_of: str | None = None
    feedback_ids: list[str] = []
    feedback_key: str | None = None  # only on a re-run from a revision plan: the review record holding the comments
    limits: Limits
    access_grant: str
    agent_task: AgentTask


@spec_schema("reqagent.agent.agent_completed/1.0", "architecture-overview.md §4.2 step 5")
class AgentCompleted(Strict):
    event: Literal["agent.completed"]
    run_id: str
    case_id: str
    task_id: str
    agent: str
    status: TaskState  # the question for a needs_human task stays in the result document (D22)
    reply_schema: str | None = None
    result_key: str | None = None
    reason: ReasonCode | None = None
    checkpoint: Checkpoint | None = None
    usage: Usage
    finished_at: datetime


# --- steps 6-7, 7a-7d, 14-15: consolidation -----------------------------------------------
@spec_schema("reqagent.orch.consolidation_run/1.0", "architecture-overview.md §4.2 step 6, §4.8 step 13")
class ConsolidationRun(Command):
    command: Literal["consolidation.run"]
    run_id: str
    case_id: str
    round: int
    run_ids: list[str] = []
    dispatch_ids: list[str] = []
    revision_id: str | None = None
    tasks: list[TaskRef]
    failed_tasks: list[FailedTask] = []
    reused_task_ids: list[str] = []
    open_questions: list[str] = []
    feedback_key: str | None = None
    feedback_ids: list[str] = []
    previous_outputs: list[Output] = []
    outputs: list[Kind]


class PolicyFlag(Strict):
    req_id: str
    policy_id: str
    mark: MarkClass | None = None
    reason: str | None = None  # the verdict text; the orchestrator never keeps it (it is removed before logging)

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_code(cls, v):
        """The specs write marks as people read them ("Does not match policy"); the code is the same words in snake case."""
        return v.strip().lower().replace(" ", "_") if isinstance(v, str) else v


@spec_schema("reqagent.consolidation.consolidation_completed/1.0", "architecture-overview.md §4.2 step 7")
class ConsolidationCompleted(Strict):
    event: Literal["consolidation.completed"]
    run_id: str | None = None
    case_id: str
    final: bool = False  # true for a closed case's final version (step 15)
    outputs: list[Output]
    open_items: int
    provenance_key: str
    review_pack_key: str
    policy_flags: list[PolicyFlag] = []  # IDs and marks only; the review request lists them (§4.2 step 8)
    usage: dict
    finished_at: datetime


class Finding(Strict):
    finding_id: str
    class_: StoppingClass = Field(alias="class")
    req_id: str
    location: dict


@spec_schema("reqagent.consolidation.consolidation_held/1.0", "architecture-overview.md §4.10 step 7a")
class ConsolidationHeld(Strict):
    event: Literal["consolidation.held"]
    case_id: str
    round: int
    hold_id: str
    findings: list[Finding]


@spec_schema("reqagent.orch.guardrail_review_request/1.0", "architecture-overview.md §4.10 step 7b")
class GuardrailReviewRequest(Command):
    command: Literal["guardrail.review.request"]
    case_id: str
    round: int
    hold_id: str
    owner_role: str
    channels: list[Channel]
    finding_ids: list[str]  # IDs and classes only; the owner reads the finding through the UI
    classes: list[StoppingClass]


class FindingDecision(Strict):
    finding_id: str
    decision: Literal["fix", "allow"]
    comment: str | None = None  # with fix
    reason: str | None = None  # with allow

    @model_validator(mode="after")
    def _explained(self):
        if (self.decision == "fix" and not self.comment) or (self.decision == "allow" and not self.reason):
            raise ValueError("fix needs a comment; allow needs a reason")
        return self


@spec_schema("reqagent.review.guardrail_review_decided/1.0", "architecture-overview.md §4.10 step 7c")
class GuardrailReviewDecided(Strict):
    event: Literal["guardrail.review.decided"]
    case_id: str
    hold_id: str
    decided_by: str
    role: str
    decisions: list[FindingDecision]
    decided_at: datetime


@spec_schema("reqagent.orch.consolidation_resume/1.0", "architecture-overview.md §4.10 step 7d")
class ConsolidationResume(Command):
    command: Literal["consolidation.resume"]
    case_id: str
    round: int
    hold_id: str
    decisions: list[FindingDecision]


class ClosedBy(Strict):
    person_id: str
    role: str


@spec_schema("reqagent.orch.consolidation_finalize/1.0", "architecture-overview.md §4.9 step 14")
class ConsolidationFinalize(Command):
    command: Literal["consolidation.finalize"]
    case_id: str
    round: int
    review_id: str
    reason: str
    closed_by: ClosedBy
    basis: list[Output]


@spec_schema("reqagent.consolidation.consolidation_failed/1.0", "plan GAP-006")
class ConsolidationFailed(Strict):
    event: Literal["consolidation.failed"]
    case_id: str
    round: int
    reason: ReasonCode
    detail: str
    checkpoint: Checkpoint | None
    failed_at: datetime


# --- steps 7e-7f, 11a-11b, 15a-15b: publishing ------------------------------------------------
class DocumentToPublish(Strict):
    kind: Kind
    doc_id: str
    version: int | Literal["final"]
    key: str
    renditions: dict[Literal["md", "pdf"], str]
    content_sha256: str | None = None  # the Publisher checks it against the file it reads


@spec_schema("reqagent.orch.publish_request/1.0", "architecture-overview.md §4.11 step 7e")
class PublishRequest(Command):
    command: Literal["publish.request"]
    case_id: str
    round: int
    mode: Literal["draft", "approved", "closed"]
    documents: list[DocumentToPublish]  # keys and hashes only; the Publisher reads the files
    destinations: list[str]
    classification: str


@spec_schema("reqagent.publisher.publish_completed/1.0", "architecture-overview.md §4.11 step 7f")
class PublishCompleted(Strict):
    event: Literal["publish.completed"]
    case_id: str
    round: int
    mode: Literal["draft", "approved", "closed"]
    published: list[Published]
    failed: list[dict]
    published_at: datetime


@spec_schema("reqagent.publisher.publish_failed/1.0", "plan GAP-006; §4.11 a failed publish still goes to review")
class PublishFailed(Strict):
    event: Literal["publish.failed"]
    case_id: str
    round: int
    mode: Literal["draft", "approved", "closed"]
    reason: ReasonCode
    detail: str
    failed_at: datetime


class DocumentVersion(Strict):
    version: int
    round: int
    status: DocStatus
    was: DocStatus | None = None
    approved_by_role: str | None = None
    approved_at: datetime | None = None
    published_at: datetime
    content_sha256: str
    url: str


@spec_schema("reqagent.repository.document_record/1.0", "architecture-overview.md §4.11")
class DocumentRecord(Strict):
    doc_id: str
    case_id: str
    title: str
    current: int  # the approved version if there is one, otherwise the latest draft
    versions: list[DocumentVersion]
    renditions: list[Literal["json", "md", "pdf"]]


# --- steps 8-9, 12: review ---------------------------------------------------------------------------
@spec_schema("reqagent.orch.review_request/1.0", "architecture-overview.md §4.2 step 8")
class ReviewRequest(Command):
    command: Literal["review.request"]
    run_id: str
    case_id: str
    review_id: str
    round: int
    reviewer_role: str
    channels: list[Channel]
    outputs: list[Output]
    review_pack_key: str
    published: list[Published]
    open_question_ids: list[str]
    policy_flags: list[PolicyFlag]
    failed_tasks: list[FailedTask]
    changes_since_last_round: dict | None
    rounds_left: int
    feedback_types: list[FeedbackType]
    choices: list[Literal["approved", "rejected", "closed"]]


class FeedbackItem(Strict):
    feedback_id: str
    type: FeedbackType
    about: dict[Literal["req_id", "question_id", "policy_flag", "topic_id"], str]
    comment: str


@spec_schema("reqagent.review.review_decided/1.0", "architecture-overview.md §4.2 step 9")
class ReviewDecided(Strict):
    event: Literal["review.decided"]
    run_id: str
    case_id: str
    review_id: str
    round: int
    decision: Literal["approved", "rejected", "closed"]
    decided_by: str
    role: str
    channel: str
    feedback: list[FeedbackItem] = []
    feedback_key: str | None = None
    close_reason: str | None = None  # GAP-011
    decided_at: datetime

    @model_validator(mode="after")
    def _decision_complete(self):
        if self.decision == "rejected" and not self.feedback:
            raise ValueError("rejected needs at least one feedback point")
        if self.decision == "closed" and not self.close_reason:
            raise ValueError("closed needs a close_reason")
        return self


class RevisionAction(Strict):
    action_id: str
    action: Literal["consolidate_only", "rerun_task", "revise_context"]
    feedback_ids: list[str]
    targets: dict[str, list[str]]
    new_task_id: str | None = None
    scope: RevisionScope | None = None


@spec_schema("reqagent.orch.revision_plan/1.0", "architecture-overview.md §4.8 step 12")
class RevisionPlan(Command):
    command: Literal["revision.plan"]
    revision_id: str
    case_id: str
    round: int
    from_review_id: str
    actions: list[RevisionAction]
    brain_started: bool
    reused: dict[str, list[str]]
    then: str
    posted_to: list[Channel]


# --- steps 16-17: archive -------------------------------------------------------------------------
@spec_schema("reqagent.orch.archive_write/1.0", "architecture-overview.md §4.9 step 16")
class ArchiveWrite(Command):
    command: Literal["archive.write"]
    case_id: str
    final_status: Literal["done", "closed"]
    final_outputs: list[Output]
    include: list[str]
    classification: str


@spec_schema("reqagent.archive.archive_written/1.0", "architecture-overview.md §4.9 step 17")
class ArchiveWritten(Strict):
    event: Literal["archive.written"]
    case_id: str
    final_status: Literal["done", "closed"]
    archive_key: str
    written_at: datetime


# --- records (§4.3, §4.5) ------------------------------------------------------------------------
class RunStep(Strict):
    step: str
    status: Literal["running", "done", "failed"]
    started_at: datetime
    finished_at: datetime | None = None


class RunTask(Strict):
    task_id: str
    agent: str
    depends_on: list[str]
    status: TaskState
    attempts: int


@spec_schema("reqagent.orch.run_record/1.0", "architecture-overview.md §4.3")
class RunRecord(Strict):
    run_id: str
    case_id: str
    trace_id: str
    package_id: str | None
    state: RunState
    steps: list[RunStep]
    dispatch_id: str | None
    tasks: list[RunTask]
    failures: list[dict]
    updated_at: datetime


@spec_schema("reqagent.orch.case_record/1.0", "architecture-overview.md §4.3")
class CaseRecord(Strict):
    case_id: str
    state: CaseState
    runs: list[dict]
    organise_lock: str | None
    consolidation: dict
    round: int
    review: dict | None
    updated_at: datetime


@spec_schema("reqagent.orch.failure_record/1.0", "architecture-overview.md §4.5")
class FailureRecord(Strict):
    task_id: str | None = None
    step: str
    status: Literal["failed"]
    reason: ReasonCode
    detail: str
    failed_in: str
    attempts: int
    checkpoint: Checkpoint | None
    first_failed_at: datetime
    failed_at: datetime


# --- requirement with its rationale (§3.1); used by consolidation ------------------------------------
class RationaleStep(Strict):
    n: int
    type: Literal["evidence", "finding", "policy", "decision", "inference"]
    text: str
    source: dict | None = None  # evidence, finding, policy, decision: what it rests on, with a word-for-word quote
    from_: list[int] | None = Field(default=None, alias="from")  # inference: the earlier steps it rests on


@spec_schema("reqagent.requirement/1.0", "architecture-overview.md §3.1")
class Requirement(Strict):
    req_id: str
    version: int
    statement: str
    rationale: list[RationaleStep]
    unverified: bool
    checks: dict[str, bool]


spec_schema("reqagent.policy/1.0", "architecture-overview.md §5.1")(Policy)

MESSAGE_MODELS = {
    "package.ingested": PackageIngested, "package.rejected": PackageRejected,
    "context.run": ContextRun, "context.completed": ContextCompleted, "context.failed": ContextFailed,
    "context.revise": ContextRevise, "context.update": ContextUpdate, "context.updated": ContextUpdated,
    "agent.run": AgentRun, "agent.completed": AgentCompleted,
    "consolidation.run": ConsolidationRun, "consolidation.completed": ConsolidationCompleted,
    "consolidation.held": ConsolidationHeld, "guardrail.review.request": GuardrailReviewRequest,
    "guardrail.review.decided": GuardrailReviewDecided, "consolidation.resume": ConsolidationResume,
    "consolidation.finalize": ConsolidationFinalize, "consolidation.failed": ConsolidationFailed,
    "publish.request": PublishRequest, "publish.completed": PublishCompleted, "publish.failed": PublishFailed,
    "review.request": ReviewRequest, "review.decided": ReviewDecided, "revision.plan": RevisionPlan,
    "archive.write": ArchiveWrite, "archive.written": ArchiveWritten,
}
