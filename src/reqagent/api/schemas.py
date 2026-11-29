"""Request and response models of every API route. The UI's TypeScript types are generated from the OpenAPI schema
these produce (`npm --prefix ui run types`), so the UI and the backend share one definition."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Scalar = str | int | float | bool | None
Status = Literal["waiting", "running", "done", "partial", "held", "failed", "skipped", "rejected"]  # partial: some tasks failed among answered ones


class SignIn(BaseModel):
    person_id: str


class Person(BaseModel):
    person_id: str
    name: str
    roles: list[str]


class Ok(BaseModel):
    ok: bool = True


class CaseSummary(BaseModel):
    case_id: str
    state: str
    round: int
    trace_id: str
    created_at: datetime
    updated_at: datetime
    review_open: bool


class Run(BaseModel):
    run_id: str
    round: int
    state: str
    started_by: str
    package_id: str | None
    created_at: datetime
    updated_at: datetime


class Task(BaseModel):
    task_id: str
    run_id: str
    agent: str
    depends_on: list[str]
    state: str
    attempts: int
    result_key: str | None
    reason_code: str | None


class Failure(BaseModel):
    failure_id: int
    run_id: str | None
    task_id: str | None
    step: str
    reason_code: str
    detail: str | None
    at: datetime


class PendingReview(BaseModel):
    kind: str
    review_id: str
    run_id: str | None = None
    round: int | None = None
    reviewer_role: str | None = None
    choices: list[str] = []


class PendingHold(BaseModel):
    """A Guardrails hold waiting for a class owner: IDs and classes only."""
    hold_id: str
    round: int
    owner_role: str
    finding_ids: list[str]
    classes: list[str]


class CaseDetail(BaseModel):
    case: CaseSummary
    classification: str
    runs: list[Run]
    tasks: list[Task]
    failures: list[Failure]
    review: PendingReview | None
    hold: PendingHold | None = None
    stopped_at: str | None = None  # the orchestrator step a failed case stopped in
    can_resume: bool = False  # a platform admin can resume it from its checkpoint


class PromptLogged(BaseModel):
    name: str  # <step>/<file>, the record's name under the case's prompts
    step: str
    model: str | None
    outcome: str  # answered | replayed | failed: <why>
    at: datetime


class PromptRecord(PromptLogged):
    run_id: str | None
    prompt: dict[str, Any]  # what the model saw: its system text and messages
    response: dict[str, Any] | None


class MessageSent(BaseModel):
    channel: str  # inbox | email | slack
    recipient: str
    kind: str
    ref_id: str
    links: list[str]
    sent_at: datetime


class ModelEval(BaseModel):
    step: str
    model: str | None
    calls: int
    answered: int
    failed: int
    refused: int
    replayed: int
    answered_share: float
    tokens_in_avg: int | None
    tokens_out_avg: int | None
    seconds_avg: float | None


class MemoryRow(BaseModel):
    label: str
    value: str


class MemoryView(BaseModel):
    store: str  # working | case | configuration | past_data | policy_registry
    rows: list[MemoryRow]


class Learned(BaseModel):
    record_id: str
    kind: str  # requirement | decision | open_question | term
    text: str
    created_at: datetime


class ResumeIn(BaseModel):
    note: str | None = None  # why it is resumed; kept in the audit record's target


class Resumed(BaseModel):
    case_id: str
    resumed_from: str


class GraphNode(BaseModel):
    id: str
    label: str
    parent: str | None
    status: Status
    calls: int
    retries: int


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    message: str
    status: Literal["waiting", "active", "done"]


class Graph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class StepRecord(BaseModel):
    step_io_id: int
    component: str
    run_id: str | None
    round: int | None
    status: str
    started_at: datetime
    ended_at: datetime | None
    content_visible: bool
    input: object = None
    output: object = None
    checks: object = None
    reasoning: object = None


class MetricsStep(BaseModel):
    step: str
    run_id: str | None
    task_id: str | None
    agent: str | None
    kind: str
    status: str
    started_at: datetime
    ended_at: datetime | None
    attempts: int
    retries: int
    duration_s: float | None
    working_s: float | None
    waiting_s: float | None
    llm_calls: int
    tool_calls: int
    repairs: int
    tokens_in: int | None
    tokens_out: int | None
    models: list[str]
    cost_usd: float | None
    list_cost_usd: float | None
    failures: list[str]


class MetricsRun(BaseModel):
    run_id: str | None
    round: int | None
    state: str | None
    elapsed_s: float
    working_s: float
    waiting_s: float
    llm_calls: int
    tool_calls: int
    repairs: int
    tokens_in: int | None
    tokens_out: int | None
    cost_usd: float | None
    list_cost_usd: float | None
    failures: int
    steps: list[MetricsStep]


class MetricsTotals(BaseModel):
    llm_calls: int
    tool_calls: int
    repairs: int
    tokens_in: int | None
    tokens_out: int | None
    cost_usd: float | None
    list_cost_usd: float | None
    failures: int


class Metrics(BaseModel):
    case_id: str
    trace_id: str
    runs: list[MetricsRun]
    totals: MetricsTotals


class Document(BaseModel):
    kind: Literal["brd", "erd", "review_pack", "provenance"]
    version: str  # "1", "2", ... or "final"
    status: str | None  # draft, approved, closed_not_approved, superseded, once published
    formats: list[Literal["json", "md", "pdf"]]
    round: int | None


class Decision(BaseModel):
    decision: str
    decided_by: str | None
    role: str | None
    at: datetime


class ReviewView(BaseModel):
    review_id: str
    round: int
    open: bool
    choices: list[str]
    rounds_left: int | None
    open_question_ids: list[str]
    policy_flags: list[dict[str, Scalar]]
    failed_tasks: list[dict[str, Scalar]]
    decided: Decision | None
    pack_visible: bool
    pack: dict[str, object] | None
    feedback_types: list[str] = []


FeedbackType = Literal["answer", "edit", "remove", "accept_flag", "recheck", "missing_or_wrong", "add"]


class FeedbackIn(BaseModel):
    """One typed feedback point (§4.2 step 9): its type, what it is attached to, and the reviewer's comment."""
    model_config = ConfigDict(extra="forbid")
    type: FeedbackType
    about: dict[Literal["req_id", "question_id", "policy_flag", "topic_id"], str] = {}
    comment: str = Field(min_length=1)


class DecisionIn(BaseModel):
    decision: Literal["approved", "rejected", "closed"]
    close_reason: str | None = None
    feedback: list[FeedbackIn] = []
    confirm_plan: bool = False  # M15: the reviewer was shown the revision plan and confirmed it


class PlanPreviewIn(BaseModel):
    feedback: list[FeedbackIn] = Field(min_length=1)


class PlanAction(BaseModel):
    action_id: str
    action: Literal["consolidate_only", "rerun_task", "revise_context"]
    feedback_ids: list[str]
    targets: dict[str, list[str]]
    new_task_id: str | None = None


class PlanPreview(BaseModel):
    """The revision plan a rejection would trigger (§4.8 step 12), shown before the reviewer confirms it (M15)."""
    revision_id: str
    round: int
    from_review_id: str
    actions: list[PlanAction]
    brain_started: bool
    reused: dict[str, list[str]]
    then: str


class HoldFinding(BaseModel):
    """A finding by ID, class and location; never the matched text."""
    model_config = ConfigDict(populate_by_name=True)
    finding_id: str
    class_: str = Field(alias="class")
    req_id: str | None
    location: dict[str, Scalar]
    owner_role: str
    state: Literal["open", "decided"]
    decision: Literal["fix", "allow"] | None = None
    comment: str | None = None
    reason: str | None = None
    decided_by: str | None = None


class HoldView(BaseModel):
    hold_id: str
    case_id: str
    round: int
    open: bool
    findings: list[HoldFinding]
    mine: list[str]  # the findings the signed-in person decides now


class FindingDecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    finding_id: str
    decision: Literal["fix", "allow"]
    comment: str | None = None  # with fix
    reason: str | None = None  # with allow


class HoldDecisionIn(BaseModel):
    decisions: list[FindingDecisionIn] = Field(min_length=1)


class HoldDecisionOut(BaseModel):
    hold_id: str
    decided: list[str]


class SourcePart(BaseModel):
    """One part of the case's sources, as the case source viewer shows it (GAP-022)."""
    part_id: str
    source: str
    kind: str
    text: str | None
    locator: dict[str, object] | None
    speaker: dict[str, object] | None
    visibility: str
    flags: list[str]
    quarantined: bool


class DecisionOut(BaseModel):
    review_id: str
    decision: str


class Span(BaseModel):
    span_id: str
    parent_id: str | None
    name: str
    start_ns: int
    duration_ms: float
    attributes: dict[str, Scalar]


class Trace(BaseModel):
    trace_id: str
    jaeger_url: str
    available: bool
    spans: list[Span]


class Rejection(BaseModel):
    file_name: str
    reason: str


class Account(BaseModel):
    account_id: str
    company: str
    industry: str | None = None
    region: str | None = None


class PackageOut(BaseModel):
    case_id: str
    package_id: str
    status: str
    rejections: list[Rejection]


class KnowledgeDocument(BaseModel):
    doc_id: str
    title: str
    version: int
    chunks: int
    guardrails: dict[str, int] | None = None  # the Guardrails screen when indexed: parts kept and quarantined


class EvalResult(BaseModel):
    kind: Literal["agent", "retrieval", "output"]
    subject: str
    result: Literal["pass", "fail", "missing"]
    scores: dict[str, Any]
    run_at: datetime


class KnowledgeCollection(BaseModel):
    name: str
    description: str
    owner_role: str
    classification: str
    documents: list[KnowledgeDocument]
