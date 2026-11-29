"""Input and output of every capability and of each of its components (multi-agent-layer-spec.md §4.2–§4.8),
checked against the spec's worked examples. The model step's per-template answers are here too (§4.3, §6, §7)."""
from datetime import date, datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from reqagent.agents.schemas import MatchedRecord, PrecedentSummary, Verdict
from reqagent.core import messages as m
from reqagent.core.envelope import Strict
from reqagent.core.enums import PolicyResult, ReasonCode
from reqagent.core.schema_registry import spec_schema


class Open(BaseModel):
    """For the two internal call names whose payload depends on the template or the rule operation; the payload
    itself is checked by that template's or operation's own model."""
    model_config = ConfigDict(extra="allow")


# --- the outer call (§4.2) -------------------------------------------------------------------------------------
class Caller(Strict):
    agent: str
    case_id: str
    classification: str = "internal"
    model_policy: str = "external_allowed"


@spec_schema("reqagent.cap.request/1.0", "multi-agent-layer-spec.md §4.2 capability request")
class CapabilityRequest(Strict):
    call_id: str
    task_id: str
    step_id: str
    capability: str
    call: str
    input: dict
    caller: Caller


class CapabilityError(Strict):
    reason: ReasonCode
    detail: str


@spec_schema("reqagent.cap.response/1.0", "multi-agent-layer-spec.md §4.2 capability response")
class CapabilityResponse(Strict):
    call_id: str
    status: Literal["ok", "error"]
    output: dict | None
    usage: m.Usage
    duration_ms: float
    error: CapabilityError | None


# --- model step (§4.3) -----------------------------------------------------------------------------------------
@spec_schema("reqagent.cap.model.prompt_input/1.0", "multi-agent-layer-spec.md §4.3 prompt builder input")
class PromptInput(Strict):
    prompt: str  # template name@version
    step_input: dict
    repair_errors: list[dict] = []  # set by repair: the checks that failed last time


class Message(Strict):
    role: Literal["system", "user", "assistant"]
    content: str


@spec_schema("reqagent.cap.model.prompt/1.0", "multi-agent-layer-spec.md §4.3 prompt builder output")
class Prompt(Strict):
    messages: list[Message]
    output_schema_id: str
    output_schema: dict
    prompt_version: str


@spec_schema("reqagent.cap.model.request/1.0", "multi-agent-layer-spec.md §4.3 model gateway call input")
class ModelRequest(Strict):
    model_policy: str
    messages: list[Message]
    output_schema_id: str
    max_output_tokens: int
    max_reasoning_tokens: int | None = None
    timeout_s: float
    task_id: str
    step_id: str


@spec_schema("reqagent.cap.model.response/1.0", "multi-agent-layer-spec.md §4.3 model gateway call output")
class ModelResponse(Strict):
    raw_output: str
    model_ref: str
    tokens_in: int
    tokens_out: int
    reasoning_tokens: int = 0
    latency_ms: float


@spec_schema("reqagent.cap.model.parsed/1.0", "multi-agent-layer-spec.md §4.3 output parser")
class ParsedOutput(Strict):
    parsed: dict | None
    parse_error: str | None


class OutputError(Strict):
    check: str
    detail: str
    step: int | None = None


@spec_schema("reqagent.cap.model.validation/1.0", "multi-agent-layer-spec.md §4.3 output validator")
class ValidationResult(Strict):
    valid: bool
    errors: list[OutputError]
    checked: dict[str, list[str]]


class Note(Strict):
    n: int
    thought: str = Field(validation_alias=AliasChoices("note", "thought"))
    refs: list[str]


class EvidenceTrail(Strict):
    steps: list[Note]
    conclusion: str


Thought, Reasoning = Note, EvidenceTrail  # the spec's names (§4.3), used by the code


class Quote(Strict):
    source: str
    field: str
    quote: str


class ModelStepOutput(Open):
    """What a model step returns: the template's checked answer, plus the quotes, the reasoning and where it is stored."""
    quotes: list[Quote] = []
    reasoning: Reasoning | None = None
    reasoning_ref: str | None = None
    model_calls: int


# per-template answers
class LiveVerdict(Strict):
    part_id: str
    verdict: Verdict
    reason: str
    record_field: str
    quote: str
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


@spec_schema("reqagent.step.live_statement_check/1.1", "multi-agent-layer-spec.md §4.3 output schema")
class LiveStatementCheck(Strict):
    reasoning: Reasoning | None = None
    verdicts: list[LiveVerdict]
    values: dict = {}


@spec_schema("reqagent.step.live_statement_check.output/1.1", "multi-agent-layer-spec.md §4.3 capability output")
class LiveStatementCheckOutput(LiveStatementCheck):
    quotes: list[Quote] = []
    reasoning_ref: str | None = None
    model_calls: int


class TextEvidence(Strict):
    part_id: str
    role: Literal["evidence", "context"]
    text: str


class Candidate(Strict):
    doc_id: str
    source_kind: str
    text: str
    fields: dict | None = None
    ref: str | None = None
    relevance: float | None = None


@spec_schema("reqagent.step.precedent_match.input/1.0", "multi-agent-layer-spec.md §6.1 S4 input")
class PrecedentMatchInput(Strict):
    question: str
    evidence: list[TextEvidence | m.EvidencePart]
    candidates: list[Candidate]
    policies: list[m.TaskPolicy] = []


class SourcedVerdict(Strict):
    part_id: str
    verdict: Verdict
    reason: str
    source_ids: list[str] = []
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


@spec_schema("reqagent.step.precedent_match/1.0", "multi-agent-layer-spec.md §6.1 S4 output")
class PrecedentMatch(Strict):
    reasoning: Reasoning | None = None
    matches: list[MatchedRecord]
    verdicts: list[SourcedVerdict]
    summary_verdict: PrecedentSummary
    values: dict = {}


@spec_schema("reqagent.step.research_query_plan/1.0", "multi-agent-layer-spec.md §6.3 S2 output")
class ResearchQueryPlan(Strict):
    queries: list[str] = Field(min_length=1, max_length=3)


class Sentence(Strict):
    text: str
    source_id: str
    block_id: str | None = None
    quote: str


@spec_schema("reqagent.step.research_draft/1.0", "multi-agent-layer-spec.md §6.3 S5 output")
class ResearchDraft(Strict):
    meaning: str | None
    meaning_in_this_case: str | None
    sentences: list[Sentence]
    verdicts: list[SourcedVerdict]
    values: dict = {}


class JudgedRequirement(Strict):
    req_id: str
    text: str
    fields: dict = {}


@spec_schema("reqagent.step.policy_judge.input/1.0", "multi-agent-layer-spec.md §7 S4 input")
class PolicyJudgeInput(Strict):
    requirement: JudgedRequirement
    policies: list[m.TaskPolicy]


class JudgedResult(Strict):
    req_id: str
    policy_id: str
    version: str
    result: PolicyResult
    requirement_quote: str
    policy_quote: str
    reason: str
    checked_by: Literal["agent"] = "agent"
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


@spec_schema("reqagent.step.policy_judge/1.0", "multi-agent-layer-spec.md §7 S4 output")
class PolicyJudge(Strict):
    reasoning: Reasoning | None = None
    results: list[JudgedResult]


# --- retrieval (§4.4) --------------------------------------------------------------------------------------------
@spec_schema("reqagent.cap.retrieval.index_record/1.0", "multi-agent-layer-spec.md §4.4 index records")
class IndexRecord(Strict):
    doc_id: str
    source_kind: Literal["part", "decision", "requirement", "answer"]
    text: str
    fields: dict
    ref: str
    vector_ref: str | None = None
    index_version: str | None = None


@spec_schema("reqagent.cap.retrieval.request/1.0", "multi-agent-layer-spec.md §4.4 query builder input")
class SearchRequest(Strict):
    call: Literal["case.search", "past_data.search"] | None = None
    query_text: str
    filters: dict = {}
    k: int = 5


@spec_schema("reqagent.cap.retrieval.queries/1.0", "multi-agent-layer-spec.md §4.4 query builder output")
class Queries(Strict):
    keyword_query: list[str]
    semantic_query: str
    filters: dict
    k: int
    candidates_per_retriever: int


class Scored(Strict):
    doc_id: str
    score: float


@spec_schema("reqagent.cap.retrieval.candidates/1.0", "multi-agent-layer-spec.md §4.4 keyword and vector retrievers")
class Candidates(Strict):
    candidates: list[Scored]
    total: int


class Fused(Strict):
    doc_id: str
    fused: float


@spec_schema("reqagent.cap.retrieval.merged/1.0", "multi-agent-layer-spec.md §4.4 merge")
class Merged(Strict):
    merged: list[Fused]


class Dropped(Strict):
    doc_id: str
    reason: str


@spec_schema("reqagent.cap.retrieval.filtered/1.0", "multi-agent-layer-spec.md §4.4 filter")
class Filtered(Strict):
    allowed: list[str]
    dropped: list[Dropped]


class RankedItem(Strict):
    doc_id: str
    relevance: float


@spec_schema("reqagent.cap.retrieval.ranked/1.0", "multi-agent-layer-spec.md §4.4 re-ranker")
class Ranked(Strict):
    ranked: list[RankedItem]


class Hit(Strict):
    doc_id: str
    source_kind: str
    text: str
    ref: str
    relevance: float
    fields: dict | None = None


class RetrievalSearchRecord(Strict):
    tool: str
    query: str
    filters: dict = {}
    results: int
    dropped: dict[str, int] = {}


@spec_schema("reqagent.cap.retrieval.packed/1.0", "multi-agent-layer-spec.md §4.4 result packer, the capability output")
class Packed(Strict):
    results: list[Hit]
    search_record: RetrievalSearchRecord


# --- live system call (§4.5) ------------------------------------------------------------------------------------
class LiveReadInput(Strict):
    entity_id: str


@spec_schema("reqagent.cap.live.tool_resolution/1.0", "multi-agent-layer-spec.md §4.5 tool resolver")
class ToolResolution(Strict):
    system: str
    tool: str
    pattern: str


@spec_schema("reqagent.cap.live.tool_args/1.0", "multi-agent-layer-spec.md §4.5 argument builder")
class ToolArgs(Strict):
    tool: str
    arguments: dict


@spec_schema("reqagent.cap.live.connector_exchange/1.0", "multi-agent-layer-spec.md §4.5 connector")
class ConnectorExchange(Strict):
    request: dict
    response: dict


class LiveRecord(Strict):
    entity_id: str
    system: str
    title: str
    status: str
    fields: dict
    links: list = []
    last_changed_at: datetime | None = None


@spec_schema("reqagent.cap.live.normalised/1.0", "multi-agent-layer-spec.md §4.5 response normaliser")
class Normalised(Strict):
    record: LiveRecord


class ContentFinding(Strict):
    field: str
    check: str
    detail: str | None = None


@spec_schema("reqagent.cap.live.content_check/1.0", "multi-agent-layer-spec.md §4.5 content check")
class ContentCheck(Strict):
    verdict: Literal["pass", "fail"]
    findings: list[ContentFinding]


class LiveSearchRecord(Strict):
    tool: str
    query: str
    results: int


@spec_schema("reqagent.cap.live.read_output/1.0", "multi-agent-layer-spec.md §4.5 snapshot writer, the capability output")
class LiveReadOutput(Strict):
    record: LiveRecord | None
    snapshot_key: str | None = None
    read_at: datetime | None = None
    content_check: Literal["pass", "fail"] | None = None  # fail: the fields that failed were withheld
    search_record: LiveSearchRecord
    not_permitted: str | None = None  # the account may not see the record's project (no record read)


# --- web research (§4.6) ----------------------------------------------------------------------------------------
class WebSearchInput(Strict):
    queries: list[str] = Field(min_length=1)


class WebResult(Strict):
    url: str
    title: str
    snippet: str


@spec_schema("reqagent.cap.web.search_results/1.0", "multi-agent-layer-spec.md §4.6 search via the tool gateway")
class SearchResults(Strict):
    query: str
    results: list[WebResult]


class DroppedUrl(Strict):
    url: str
    reason: str


class WebSearchRecord(Strict):
    tool: str
    query: str
    results: int
    allowed: int


@spec_schema("reqagent.cap.web.allowed/1.0", "multi-agent-layer-spec.md §4.6 allow-list filter")
class AllowedResults(Strict):
    allowed: list[str]
    dropped: list[DroppedUrl]
    search_record: WebSearchRecord


@spec_schema("reqagent.cap.web.search_output/1.0", "multi-agent-layer-spec.md §6.3 S3: public_sources.search output")
class WebSearchOutput(Strict):
    allowed: list[str]
    dropped: list[DroppedUrl]
    search_record: list[WebSearchRecord]


class FetchInput(Strict):
    urls: list[str]


class FetchedPage(Strict):
    url: str
    status: int
    content_type: str
    bytes: int
    fetched_at: datetime


class Block(Strict):
    block_id: str
    locator: str
    text: str


@spec_schema("reqagent.cap.web.extracted/1.0", "multi-agent-layer-spec.md §4.6 content extractor")
class ExtractedContent(Strict):
    url: str
    blocks: list[Block]


class PageCheck(Strict):
    verdict: Literal["pass", "fail"]
    dropped_blocks: list[str]


class StoredPage(Strict):
    source_id: str
    url: str
    page_key: str
    fetched_at: datetime
    blocks: list[Block]
    page_check: Literal["pass", "fail"]  # fail: the blocks that failed were dropped


class FetchSearchRecord(Strict):
    tool: str
    pages: int
    dropped_by_page_check: int
    note: str | None = None


@spec_schema("reqagent.cap.web.fetch_output/1.0", "multi-agent-layer-spec.md §4.6 page store, the capability output")
class FetchOutput(Strict):
    pages: list[StoredPage]
    search_record: FetchSearchRecord


# --- policy registry read (§4.7) --------------------------------------------------------------------------------
class PolicyKey(Strict):
    model_config = ConfigDict(extra="ignore")  # a policy index entry also carries kind and title
    policy_id: str
    version: str


@spec_schema("reqagent.cap.policy_read.request/1.0", "multi-agent-layer-spec.md §4.7 input")
class PolicyReadRequest(Strict):
    call: Literal["policy_registry.read"] = "policy_registry.read"
    policy_ids: list[PolicyKey]


class PolicyRecord(Strict):
    policy_id: str
    version: str
    kind: str
    title: str
    statement: str
    check: dict
    scope: dict
    owner: str
    exception: dict | None = None
    effective_from: date | None = None  # always filled by the capability (D24); the spec's example leaves it out


@spec_schema("reqagent.cap.policy_read.output/1.0", "multi-agent-layer-spec.md §4.7 output, full records (D24)")
class PolicyReadOutput(Strict):
    policies: list[PolicyRecord]


# --- rule engine (§4.8) -----------------------------------------------------------------------------------------
class RulePair(Strict):
    req_id: str
    policy: m.TaskPolicy | PolicyRecord
    values: dict


@spec_schema("reqagent.cap.rules.policy_rules_input/1.0", "multi-agent-layer-spec.md §4.8 policy_rules input")
class PolicyRulesInput(Strict):
    op: Literal["policy_rules"] = "policy_rules"
    policies: list[m.TaskPolicy | PolicyRecord] = []
    values: dict | None = None
    pairs: list[RulePair] = []  # the Policy Agent's form: one requirement and its values per pair

    @field_validator("values", mode="before")
    @classmethod
    def _none_is_empty(cls, v):
        return v or {}


class RuleResult(Strict):
    policy_id: str
    version: str
    about: str | None = None
    result: PolicyResult
    checked_by: Literal["code"] = "code"
    reason: str


@spec_schema("reqagent.cap.rules.policy_rules_output/1.0", "multi-agent-layer-spec.md §4.8 policy_rules output")
class PolicyRulesOutput(Strict):
    passed: bool
    results: list[RuleResult]
    not_rule_type: list[str] = []


class ScopePair(Strict):
    req_id: str
    policy_id: str
    check_type: str


class NotApplicable(Strict):
    req_id: str
    policy_id: str
    reason: str


@spec_schema("reqagent.cap.rules.policy_scope_output/1.0", "multi-agent-layer-spec.md §7 S2 output")
class PolicyScopeOutput(Strict):
    pairs: list[ScopePair]
    not_applicable: list[NotApplicable]


class RuleCheckInput(Open):
    op: str


class RuleCheckOutput(Open):
    passed: bool
