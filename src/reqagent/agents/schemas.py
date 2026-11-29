"""Schemas of the agent shell, agent definitions, access grants, evaluation and result documents
(multi-agent-layer-spec.md §2, §3, §5–§7; plan GAP-016, GAP-017). Each is checked against the spec's worked examples."""
from datetime import date, datetime
from typing import Literal

from pydantic import AliasChoices, Field, model_validator

from reqagent.core import messages as m
from reqagent.core.envelope import Strict
from reqagent.core.enums import PolicyResult, ReasonCode, ReasoningMode, SpanStatus
from reqagent.core.schema_registry import spec_schema

Verdict = Literal["supports", "contradicts", "does_not_address", "not_related"]
ResultStatus = Literal["answered", "not_found", "needs_human"]
StepStatus = Literal["ok", "skipped", "repeated", "failed"]
RefusalDetail = Literal["wrong_agent", "need_not_handled", "tool_not_allowed", "schema_mismatch", "no_time_or_limits",
                        "invalid_grant", "agent_paused"]
# Summary verdicts per agent (GAP-017). The spec shows consistent, record_not_found, no_record and confirmed.
LiveSummary = Literal["consistent", "contradicted", "record_not_found", "not_permitted"]
PrecedentSummary = Literal["confirmed", "contradicted", "conflicting", "no_record"]


# --- definition (§3) ----------------------------------------------------------------------------------------
class StepReasoning(Strict):
    mode: ReasoningMode
    max_tokens: int | str | None = None  # §7 writes "400 per requirement"


class Step(Strict):
    step_id: str
    name: str
    capability: str
    call: str | None = None  # a tool call name
    op: str | None = None  # a rule engine operation
    prompt: str | None = None  # a model step's template, name@version
    input_from: dict = {}
    skip_if: str | None = None
    repeat_if: str | None = None
    on_repeat: str | dict | None = None  # the spec writes prose; definitions in config use {drop_filters} or {back_to}
    runs: str | None = None  # §7 "once per requirement", prose
    for_each: str | None = None  # the code form of `runs`: a path to the items, one capability call each
    reasoning: StepReasoning | None = None

    @model_validator(mode="after")
    def _one_target(self):
        if sum(x is not None for x in (self.call, self.op, self.prompt)) != 1:
            raise ValueError(f"step {self.step_id} needs exactly one of call, op, prompt")
        return self


class DefinitionLimits(Strict):
    llm_calls: int | str  # §7 writes "1 per requirement, with all its text policies"
    loops: int
    tool_calls: dict[str, int | str]


class Evals(Strict):
    golden_set: str
    suites: list[Literal["regression", "safety", "consistency", "capability"]]
    consistency_runs: int = 3
    thresholds: dict[str, float] = {}


@spec_schema("reqagent.agent.definition/1.0", "multi-agent-layer-spec.md §3")
class AgentDefinition(Strict):
    agent_id: str
    name: str
    version: str
    identity: str | None = None  # required by the registry, not by the spec's shorter examples
    owner: str | None = None
    status: Literal["active", "paused"] = "active"
    roles: list[str] = []
    live_systems: list[str] = []
    handles: list[str]
    reply_schema: str
    capabilities: list[str]
    tools: list[str]
    question_template: str | None = None
    evidence_limits: dict[str, int] | None = None
    limits: DefinitionLimits
    deadline: str  # ISO 8601 duration, e.g. PT5M
    attempts: int
    evals: Evals | None = None
    plan: list[Step]
    reply_map: dict[str, str] = {}


# --- shell input and output (§2.1–§2.9, §5.1, §5.3) -----------------------------------------------------------
@spec_schema("reqagent.agent.agent_run/1.0", "multi-agent-layer-spec.md §2.1, §5.1: agent.run with resume_from and feedback_key")
class AgentRunIn(m.AgentRun):
    """agent.run as the multi-agent spec gives it. core.messages.AgentRun has no resume_from or feedback_key yet;
    the shell reads them when present and otherwise resumes from its own latest checkpoint."""
    resume_from: str | None = None
    feedback_key: str | None = None


@spec_schema("reqagent.agent.intake_record/1.0", "multi-agent-layer-spec.md §2.1 output")
class IntakeRecord(Strict):
    task_id: str
    run_id: str
    case_id: str
    agent: str
    definition_version: str
    attempt: int
    deadline: datetime
    limits: m.Limits
    resume: dict | None = None  # {checkpoint_key, next_step}, or {missing: key} when the checkpoint was not found
    rerun_of: str | None = None
    feedback_ids: list[str] = []
    accepted_at: datetime


class Refusal(Strict):
    """Why task intake refused a task (§2.1 checks, §8)."""
    reason: Literal[ReasonCode.internal_error] = ReasonCode.internal_error
    detail: RefusalDetail
    why: str


class CaseFacts(Strict):
    account_id: str | None = None
    product_area: str | None = None
    region: str | None = None
    case_date: date | None = None


@spec_schema("reqagent.agent.working_context/1.0", "multi-agent-layer-spec.md §2.2")
class WorkingContext(Strict):
    task_id: str
    question: str
    inputs: dict
    evidence: list[m.EvidencePart]
    more_evidence_ids: list[str] = []
    policies: list[m.TaskPolicy] = []
    case_facts: CaseFacts
    reviewer_feedback: list[dict] = []
    working_context_key: str


@spec_schema("reqagent.agent.step_result/1.0", "multi-agent-layer-spec.md §2.3")
class StepResult(Strict):
    step_id: str
    capability: str
    call: str | None = None
    op: str | None = None
    status: StepStatus
    reason: str | None = None  # why a step was skipped or repeated, or the detail of a failure
    repeats: int = 0
    earlier: list[dict] = []  # the outputs of earlier runs of a repeated step, oldest first
    input: dict | None = None
    output: dict | None = None
    reasoning: dict | None = None  # structured mode only; stored apart, never evidence
    reasoning_ref: str | None = None
    usage: m.Usage = m.Usage()
    started_at: datetime
    finished_at: datetime
    checkpoint_key: str | None = None


@spec_schema("reqagent.agent.spend_request/1.0", "multi-agent-layer-spec.md §2.4 input")
class SpendRequest(Strict):
    task_id: str
    step_id: str
    kind: Literal["llm_call", "tool_call", "loop"]
    tool: str | None = None


@spec_schema("reqagent.agent.spend_decision/1.0", "multi-agent-layer-spec.md §2.4 output")
class SpendDecision(Strict):
    allowed: bool
    remaining: m.Limits


class CheckpointState(Strict):
    working_context_key: str
    step_results_key: str
    usage: m.Usage


@spec_schema("reqagent.agent.checkpoint/1.0", "multi-agent-layer-spec.md §2.5")
class AgentCheckpoint(Strict):
    task_id: str
    attempt: int
    after_step: str
    state: CheckpointState


class FailedCheck(Strict):
    check: str
    detail: str


@spec_schema("reqagent.agent.reply_check/1.0", "multi-agent-layer-spec.md §2.7")
class ReplyCheckResult(Strict):
    passed: bool
    checks: dict[str, bool] = {}
    failed: list[FailedCheck] = []


class Failure(Strict):
    reason: ReasonCode
    detail: str
    attempts: int
    checkpoint: m.Checkpoint | None = None


@spec_schema("reqagent.agent.agent_completed/1.1", "multi-agent-layer-spec.md §2.8, §5.3: agent.completed with failure")
class AgentCompletedIn(m.AgentCompleted):
    """agent.completed as the multi-agent spec gives it, with `failure`. core.messages.AgentCompleted carries the
    reason and checkpoint at the top level instead; the shell replies with that one."""
    failure: Failure | None = None


@spec_schema("reqagent.agent.trace_span/1.0", "multi-agent-layer-spec.md §2.9")
class TraceSpan(Strict):
    trace_id: str
    span: str
    task_id: str
    step_id: str | None = None
    capability: str | None = None
    status: SpanStatus
    duration_ms: float
    counts: dict[str, int] = {}


# --- identity and access (§2.10–§2.11.4) -----------------------------------------------------------------------
class Permission(Strict):
    action: Literal["read", "write", "call", "emit"]
    resource: str
    scope: str | dict
    components: list[str]


@spec_schema("reqagent.agent.access_grant/1.0", "multi-agent-layer-spec.md §2.11.4")
class AccessGrant(Strict):
    grant_id: str
    subject: str
    definition_version: str
    case_id: str
    task_id: str
    roles: list[str]
    permissions: list[Permission]
    readable_results: list[str] = []  # result keys of depends_on and related_to tasks (D15)
    issued_at: datetime
    expires_at: datetime
    issued_by: str
    requested_by: str


@spec_schema("reqagent.agent.audit_entry/1.0", "multi-agent-layer-spec.md §2.11.4 audit entry")
class AuditEntry(Strict):
    at: datetime
    subject: str
    grant_id: str | None
    component: str
    action: str
    resource: str
    target: str | None = None
    case_id: str | None = None
    task_id: str | None = None
    decision: Literal["allowed", "refused"]
    reason: Literal["no_grant", "expired", "revoked", "wrong_case", "wrong_component", "permission_missing"] | None = None
    checked_by: str


# --- evaluation (§2.12) -------------------------------------------------------------------------------------------
class RecordedCall(Strict):
    call: str
    input: dict
    output: dict | None = None


@spec_schema("reqagent.agent.golden_item/1.0", "multi-agent-layer-spec.md §2.12 golden set item")
class GoldenItem(Strict):
    item_id: str
    agent: str
    source: str
    labelled_by: list[str]
    agent_task: m.AgentTask
    recorded_calls: list[RecordedCall]
    expected: dict  # status, verdicts, summary_verdict, policy_results, as far as the item labels them
    tags: list[str] = []


class SuiteResult(Strict):
    items: int
    score: float | None = None
    baseline: float | None = None
    runs: int | None = None
    all_runs_passed: float | None = None
    passed: bool | None = None


@spec_schema("reqagent.agent.eval_report/1.0", "multi-agent-layer-spec.md §2.12 eval run report")
class EvalReport(Strict):
    eval_run_id: str
    agent: str
    definition_version: str
    compared_to: str | None = None
    golden_set: str
    suites: dict[str, SuiteResult]
    metrics: dict[str, float] = {}
    model_grader: dict | None = None
    result: Literal["pass", "fail"]
    approved_by: str | None = None


# --- result documents (§5.4, §6, §7; GAP-016) --------------------------------------------------------------------
class VerdictItem(Strict):
    part_id: str
    verdict: Verdict
    reason: str
    source_ids: list[str] = []
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


class Source(Strict):
    source_id: str
    kind: Literal["evidence_part", "past_record", "live_record", "public_page", "knowledge_chunk"]
    ref: str
    retrieved_at: datetime | None = None
    quote: str


class RulePolicyResult(Strict):
    policy_id: str
    version: str
    about: str | None = None
    result: PolicyResult
    reason: str
    checked_by: Literal["code"] = "code"


class SearchEntry(Strict):
    tool: str
    query: str | None = None
    filters: dict | None = None
    results: int | None = None
    allowed: int | None = None
    pages: int | None = None
    dropped_by_page_check: int | None = None
    dropped: dict[str, int] | None = None
    repeat: int | None = None
    note: str | None = None


class SearchRecord(Strict):
    searches: list[SearchEntry] = []
    note: str | None = None


class StepEntry(Strict):
    step_id: str
    status: StepStatus
    repeats: int | None = None
    reason: str | None = None


class MatchedRecord(Strict):
    doc_id: str
    match: Literal["full", "partial"]
    quote: str


class PrecedentAnswer(Strict):
    matched_records: list[MatchedRecord]
    summary_verdict: PrecedentSummary


class RecordSummary(Strict):
    status: str
    title: str
    description: str | None = None


class LiveAnswer(Strict):
    entity_id: str
    system: str | None = None
    snapshot_key: str | None = None
    read_at: datetime | None = None
    record_summary: RecordSummary | None = None
    summary_verdict: LiveSummary


class TermAnswer(Strict):
    term: str
    meaning: str | None = None
    meaning_in_this_case: str | None = None


class _ResultDocument(Strict):
    task_id: str
    agent: str
    definition_version: str
    status: ResultStatus
    question: str | None = None  # needs_human: the question for the reviewer lives here (D22)
    verdicts: list[VerdictItem] = []
    reasoning_refs: dict[str, str] = {}
    sources: list[Source] = []
    policy_results: list[RulePolicyResult] = []
    search_record: SearchRecord = SearchRecord()
    steps: list[StepEntry] = []
    checks: ReplyCheckResult | None = None
    attempts: int = 1
    usage: m.Usage = m.Usage()
    finished_at: datetime | None = None


@spec_schema("reqagent.agent.verdicts/1.0", "multi-agent-layer-spec.md §6.1, §6.2 result document (GAP-016)")
class VerdictsResult(_ResultDocument):
    answer: PrecedentAnswer | LiveAnswer


@spec_schema("reqagent.agent.term_meaning/1.0", "multi-agent-layer-spec.md §6.3 result document (GAP-016)")
class TermMeaningResult(_ResultDocument):
    answer: TermAnswer


class PolicyRequirement(Strict):
    req_id: str
    text: str
    product_area: str | None = None
    fields: dict = {}
    evidence_part_ids: list[str] = []


class PolicyIndexEntry(Strict):
    policy_id: str
    version: str
    kind: str | None = None
    title: str | None = None


@spec_schema("reqagent.agent.policy_input/1.0", "multi-agent-layer-spec.md §7 input from the consolidation layer")
class PolicyAgentInput(Strict):
    case_id: str
    round: int
    draft_key: str
    requirements: list[PolicyRequirement]
    policy_index: list[PolicyIndexEntry]


class PolicyCheckResult(Strict):
    req_id: str
    policy_id: str
    version: str
    result: PolicyResult
    checked_by: Literal["code", "agent"]
    requirement_quote: str | None = None
    policy_quote: str | None = None
    reason: str | None = None


@spec_schema("reqagent.agent.policy_results/1.0", "multi-agent-layer-spec.md §7 S6 output (GAP-016)")
class PolicyResults(Strict):
    case_id: str
    round: int
    draft_key: str
    results: list[PolicyCheckResult]
    policy_flags: list[m.PolicyFlag]  # does_not_match_policy marks, and policy_unchecked past the deadline (D32)
    usage: m.Usage


RESULT_MODELS = {"reqagent.agent.verdicts/1.0": VerdictsResult, "reqagent.agent.term_meaning/1.0": TermMeaningResult,
                 "reqagent.agent.policy_results/1.0": PolicyResults}
SUMMARY_VERDICTS = {"precedent": PrecedentSummary, "live_system_verifier": LiveSummary}
