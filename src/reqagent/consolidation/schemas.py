"""Every record and message of the consolidation layer (consolidation-layer-spec.md §3-§6). Field names are the spec's.
Spec labels appear only in docstrings, for traceability: K1 intake, K2 requirement drafter, K3 rationale checks,
K4 feedback accounting, K5 critics, K6 policy check, K7 Guardrails check, K8 hold, K9 document builder,
K10 provenance and review pack, K11 completion.

The messages the orchestrator sends and receives are reqagent.core.messages and are used unchanged at the port. Where the
consolidation spec writes one of them with more or fewer fields than the core model (`round` on consolidation.completed,
`checkpoint_key` on consolidation.held, `decided_by` on a resume decision), the spec's form is registered here as /1.1, so
the example is checked; the layer still answers the port with the core model."""
from datetime import date, datetime
from typing import Literal

from pydantic import AliasChoices, Field, RootModel, field_validator, model_validator

from reqagent.agents.schemas import PolicyCheckResult, PolicyIndexEntry
from reqagent.capabilities.schemas import Reasoning
from reqagent.core import messages as m
from reqagent.core.envelope import Strict
from reqagent.core.enums import DocStatus, FeedbackType, PolicyResult, StoppingClass
from reqagent.core.schema_registry import spec_schema

SPEC = "consolidation-layer-spec.md"
StepType = Literal["evidence", "finding", "policy", "decision", "inference"]
Version = int | Literal["final"]


# --- K1 intake ---------------------------------------------------------------------------------------------------
class Member(Strict):
    item_id: str
    part_id: str
    quote: str


class IntakeTopic(Strict):
    topic_id: str
    label: str
    members: list[Member]
    task_results: list[str] = []
    open_question: str | None = None


class ResultSource(Strict):
    source_id: str
    quote: str


class ResultRecord(Strict):
    entity_id: str
    status: str
    title: str


class ResultSummary(Strict):
    """A task result as the drafter uses it. A failed task has status `failed` and nothing else."""
    status: str
    summary_verdict: str | None = None
    meaning: str | None = None
    record_summary: ResultRecord | None = None
    sources: list[ResultSource] = []


class CaseFacts(Strict):
    account_id: str | None = None
    company: str | None = None
    product_area: str | None = None
    case_date: date | None = None


@spec_schema("reqagent.consolidation.intake/1.0", f"{SPEC} K1 output")
class Intake(Strict):
    case_id: str
    round: int
    case_facts: CaseFacts
    topics: list[IntakeTopic]
    results: dict[str, ResultSummary]
    policy_index: list[PolicyIndexEntry]
    previous_outputs: list[m.Output] | None = None
    feedback: list[m.FeedbackItem] = []


# --- K2 requirement drafter ---------------------------------------------------------------------------------------
class Decision(Strict):
    feedback_id: str
    type: FeedbackType
    comment: str
    decided_by_role: str | None = None


class Previous(Strict):
    req_id: str
    version: int
    statement: str


@spec_schema("reqagent.consolidation.draft_input/1.0", f"{SPEC} K2 input, §5.2 input")
class DraftInput(Strict):
    """Round 1 sends the topic; the round 2 example names only `topic_id` with the previous version (§5.2). `previous`
    is a list because one topic can hold several earlier requirements; the spec's single object is read as a list of one.
    `errors` lists the failed checks or findings of the earlier answer, or the hold owner's instruction (K3, K5, K8)."""
    prompt: str
    topic: IntakeTopic | None = None
    topic_id: str | None = None
    previous: list[Previous] = []
    results: dict[str, ResultSummary] = {}
    policies: list[m.TaskPolicy] = []
    decisions: list[Decision] = []
    requirement_types: list[str] = []
    fields_allowed: list[str] = []
    errors: list[str] = []

    @field_validator("previous", mode="before")
    @classmethod
    def _one_or_many(cls, v):
        return [v] if isinstance(v, dict) else v


class StepSource(Strict):
    """What a step rests on, with a word-for-word quote (architecture-overview.md §3.1, "Must cite")."""
    quote: str
    part_id: str | None = None
    task_id: str | None = None
    source_id: str | None = None
    policy_id: str | None = None
    version: str | None = None
    feedback_id: str | None = None


MUST_CITE = {"evidence": ("part_id",), "finding": ("task_id", "source_id"), "policy": ("policy_id", "version"),
             "decision": ("feedback_id",)}


class RationaleStep(Strict):
    n: int
    type: StepType
    text: str
    source: StepSource | None = None
    from_: list[int] | None = Field(default=None, alias="from")

    @model_validator(mode="after")
    def _cites(self):
        if self.type == "inference":
            if self.source is not None:
                raise ValueError("an inference has no source of its own")
            return self
        missing = [f for f in MUST_CITE[self.type] if self.source is None or not getattr(self.source, f)]
        if missing:
            raise ValueError(f"a {self.type} step must cite {', '.join(missing)} and a quote")
        return self


NoteSection = Literal["scope", "out_of_scope", "constraint", "dependency", "background"]


class ContextNote(Strict):
    """A statement that frames the requirements but asks nothing to be built (scope, out of scope, a constraint, a
    dependency on other work, background), copied word for word from one of the topic's items. The BRD lists them in
    their own sections, before the requirements."""
    section: NoteSection
    part_id: str
    quote: str


class Requirement(Strict):
    """A drafted requirement with its rationale. `estimate` is never filled (§1 rules). `title` and `user_need` are BRD
    fields the drafter may write (K2 writes "the BRD and ERD fields it can support"); the spec's K2 examples omit them."""
    req_id: str = Field(pattern=r"^(FR|NFR)-\d{2,}$")
    version: int | None = None
    topic_ids: list[str] = Field(min_length=1)
    type: str
    statement: str
    title: str | None = None
    fields: dict[str, str | int | float] = {}
    audience: str | None = None
    goal: str | None = None
    user_need: str | None = None
    criticality: str | None = None
    acceptance_criteria: list[str] = []
    acceptance_source: Literal["stated", "proposed"] | None = None  # proposed: drawn from the evidence, to confirm with the owner
    estimate: None = None
    rationale: list[RationaleStep] = Field(min_length=1)
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


@spec_schema("reqagent.consolidation.draft_output/1.0", f"{SPEC} K2 output, §5.2 output")
class DraftOutput(Strict):
    reasoning: Reasoning | None = None
    requirements: list[Requirement]
    context_notes: list[ContextNote] = []
    reasoning_ref: str | None = None


@spec_schema("reqagent.consolidation.drafts/1.0", f"{SPEC} K2: the drafts of the other topics, by topic")
class Drafts(RootModel[dict[str, DraftOutput]]):
    pass


# --- K3 rationale and value checks ---------------------------------------------------------------------------------
class CheckedRequirement(Strict):
    req_id: str
    passed: bool
    failed: list[str] = []  # the checks that failed (sent back to the drafter once)


class Unverified(Strict):
    req_id: str
    reasons: list[str]


class DroppedStep(Strict):
    req_id: str
    n: int
    check: str


@spec_schema("reqagent.consolidation.rationale_checks/1.0", f"{SPEC} K3 output")
class RationaleCheckResult(Strict):
    checked: list[CheckedRequirement]
    rebuilt: list[str]
    unverified: list[Unverified]
    dropped_steps: list[DroppedStep]


# --- K4 feedback accounting ----------------------------------------------------------------------------------------
class FeedbackResolution(Strict):
    feedback_id: str
    status: Literal["addressed", "not_addressed"]
    req_ids: list[str] = []
    how: str | None = None
    reason: str | None = None

    @model_validator(mode="after")
    def _explained(self):
        if self.status == "addressed" and not self.how:
            raise ValueError("an addressed point says how")
        if self.status == "not_addressed" and not self.reason:
            raise ValueError("a point not addressed says why")
        return self


@spec_schema("reqagent.consolidation.feedback_accounting/1.0", f"{SPEC} K4 output, §5.3")
class FeedbackAccounting(Strict):
    feedback_resolution: list[FeedbackResolution]
    missing: list[str] = []


# --- K5 critics ------------------------------------------------------------------------------------------------------
CriticCheck = Literal["vague_terms", "acceptance_criteria_present", "every_topic_covered", "duplicate_ids_or_fields",
                      "unconfirmed_basis", "conflicting_requirements", "ambiguity"]


class CriticFinding(Strict):
    finding_id: str
    check: CriticCheck
    req_id: str | None = None
    req_ids: list[str] | None = None
    severity: Literal["minor", "major"]
    fixable: bool
    note: str | None = None
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


@spec_schema("reqagent.consolidation.critic_findings/1.0", f"{SPEC} K5 output")
class CriticReport(Strict):
    rule_findings: list[CriticFinding]
    model_findings: list[CriticFinding]
    reasoning: Reasoning | None = None
    reasoning_ref: str | None = None


class Fixed(Strict):
    """A finding the fix pass closed: the new acceptance criteria, or the new statement."""
    finding_id: str
    req_id: str
    acceptance_criteria: list[str] = []
    statement: str | None = None


class NotFixed(Strict):
    finding_id: str
    req_id: str
    reason: str


@spec_schema("reqagent.consolidation.critic_fixes/1.0", f"{SPEC} K5 after the fix pass")
class CriticFixes(Strict):
    fixed: list[Fixed]
    not_fixed: list[NotFixed]
    critic_notes: list[str]


# --- K6 policy check (the Policy Agent's input is reqagent.agent.policy_input/1.0) -------------------------------
@spec_schema("reqagent.consolidation.policy_check/1.0", f"{SPEC} K6 output")
class PolicyCheckOutput(Strict):
    results: list[PolicyCheckResult]
    policy_flags: list[m.PolicyFlag]


# --- K7 Guardrails check, K8 hold ------------------------------------------------------------------------------------
class TextToCheck(Strict):
    text_id: str  # "<req_id or question_id>.<field>"
    text: str


@spec_schema("reqagent.consolidation.guardrails_input/1.0", f"{SPEC} K7 input")
class GuardrailsCheckInput(Strict):
    call: Literal["guardrails.check"]
    texts: list[TextToCheck]
    stopping_classes: list[StoppingClass]
    case_classification: str
    audience: str


@spec_schema("reqagent.consolidation.guardrails_result/1.0", f"{SPEC} K7 output, §4")
class GuardrailsCheckResult(Strict):
    verdict: Literal["pass", "stop"]
    stopping_findings: list[m.Finding]
    other_findings: list[m.Finding] = []  # insider information in engineering-only text (K7: judged by audience)
    escaped_for: list[str]


@spec_schema("reqagent.consolidation.consolidation_held/1.1", f"{SPEC} §4 K8 output")
class HeldAsSpecified(m.ConsolidationHeld):
    checkpoint_key: str


class DecidedBy(Strict):
    person_id: str
    role: str


class ResumeDecision(m.FindingDecision):
    decided_by: DecidedBy | None = None
    decided_at: datetime | None = None


@spec_schema("reqagent.consolidation.consolidation_resume/1.1", f"{SPEC} §4 input")
class ResumeAsSpecified(m.ConsolidationResume):
    decisions: list[ResumeDecision]


class AllowedFinding(Strict):
    """A finding the class owner allowed (§4): it covers that text only, the field and the SHA-256 of what was checked."""
    finding_id: str
    class_: StoppingClass = Field(alias="class")
    req_id: str
    reason: str
    field: str | None = None
    text_sha256: str | None = None


# --- K9 document builder -------------------------------------------------------------------------------------------
class WhyStep(Strict):
    n: int
    text: str
    cite: str | None = None


class PolicyCheck(Strict):
    policy_id: str
    version: str
    result: PolicyResult


class Checks(Strict):
    verified_against: list[str]
    policies: list[PolicyCheck]


class Mark(Strict):
    mark: str
    detail: str | None = None
    cite: str | None = None


class _DocRequirement(Strict):
    req_id: str
    title: str
    criticality: str | None
    tracked_in: str | None
    why: list[WhyStep]
    conclusion: str | None
    checks: Checks
    marks: list[Mark]
    unverified: bool


class BrdRequirement(_DocRequirement):
    statement: str
    type: str
    audience: str | None
    goal: str | None
    user_need: str | None


class ErdRequirement(_DocRequirement):
    summary: str
    details: str
    type: Literal["FR", "NFR"]
    acceptance_criteria: list[str]
    acceptance_source: Literal["stated", "proposed"] | None = None
    estimate: None = None


class Summary(Strict):
    requirements: int
    by_criticality: dict[str, int]
    open_questions: int
    marks: int
    pending_estimates: int
    sources: list[str]


class Approval(Strict):
    approved_by_role: str
    approved_at: datetime
    round: int


class OpenQuestionEntry(Strict):
    id: str
    question_id: str
    question: str
    cite: str | None = None


class ReviewNote(Strict):
    note: str
    req_ids: list[str]


class DecisionInReview(Strict):
    feedback_id: str
    round: int
    comment: str
    by_role: str | None
    req_ids: list[str]
    how: str | None


class Evidence(Strict):
    kind: str
    where: str
    quote: str
    part_id: str | None = None
    task_id: str | None = None
    policy_id: str | None = None
    feedback_id: str | None = None
    speaker: str | None = None


class Closed(Strict):
    by_role: str
    reason: str
    at_round: int


class OpenItems(Strict):
    open_questions: list[str]
    feedback_not_addressed: list[str]
    policy_marks: list[str]
    unverified: list[str]
    critic_notes: list[str]
    pending_estimates: list[str]


class _Document(Strict):
    doc_id: str
    case_id: str
    title: str
    version: Version
    round: int
    status: DocStatus
    generated_at: datetime
    content_sha256: str
    approval: Approval | None
    closed: Closed | None = None  # a closed case's final version (§6)
    open_items: OpenItems | None = None
    summary: Summary
    open_questions: list[OpenQuestionEntry]
    review_notes: list[ReviewNote]
    decisions_in_review: list[DecisionInReview]
    evidence: dict[str, Evidence]


@spec_schema("reqagent.brd/1.0", f"{SPEC} K9 canonical JSON")
class BRD(_Document):
    doc: Literal["brd"]
    requirements: list[BrdRequirement]
    context: dict[NoteSection, list[dict]] = {}  # section -> [{quote, cite}]: what frames the requirements


@spec_schema("reqagent.erd/1.0", f"{SPEC} K9 canonical JSON (the ERD)")
class ERD(_Document):
    doc: Literal["erd"]
    requirements: list[ErdRequirement]


@spec_schema("reqagent.consolidation.final_header/1.0", f"{SPEC} §6 output: the final documents' header")
class FinalHeader(Strict):
    doc: m.Kind
    version: Literal["final"]
    case_id: str
    status: Literal[DocStatus.closed_not_approved]
    closed: Closed
    open_items: OpenItems


class DocumentOutput(m.Output):
    version: Version


@spec_schema("reqagent.consolidation.outputs/1.0", f"{SPEC} K9 output")
class Outputs(Strict):
    outputs: list[DocumentOutput]


# --- K10 provenance and review pack ---------------------------------------------------------------------------------
class RequirementProvenance(Strict):
    topic_ids: list[str]
    task_ids: list[str]
    part_ids: list[str]
    policy_ids: list[str]
    feedback_ids: list[str]


class QuestionProvenance(Strict):
    topic_ids: list[str]
    part_ids: list[str]


@spec_schema("reqagent.provenance/1.0", f"{SPEC} K10 provenance index")
class Provenance(Strict):
    case_id: str
    version: Version
    requirements: dict[str, RequirementProvenance]
    open_questions: dict[str, QuestionProvenance]


class PackRequirement(Strict):
    req_id: str
    statement: str
    rationale_ref: str
    marks: list[str]


class PackQuestion(Strict):
    question_id: str
    question: str
    source_quote: str
    part_id: str


class PolicyMark(Strict):
    req_id: str
    policy_id: str
    mark: str
    reason: str | None
    policy_quote: str | None = None


class CriticNote(Strict):
    finding_id: str
    req_id: str | None = None
    req_ids: list[str] | None = None
    note: str


class Change(Strict):
    req_id: str
    what: str
    because: list[str]


class MarkRemoved(Strict):
    req_id: str
    mark: str


class Changes(Strict):
    from_version: int
    to_version: int
    changed: list[Change]
    added: list[str]
    removed: list[str]
    answered_questions: list[str]
    marks_removed: list[MarkRemoved]
    critic_notes_closed: list[str]
    critic_notes_open: list[str]


@spec_schema("reqagent.consolidation.review_pack_changes/1.0", f"{SPEC} §5.4: what K10 adds in round 2")
class ChangesSection(Strict):
    changes_since_last_round: Changes


@spec_schema("reqagent.consolidation.review_pack/1.0", f"{SPEC} K10 review pack; plan GAP-016 lists")
class ReviewPack(Strict):
    """The last four lists are the review pack's lists the spec names in prose (K2 limits, K5 limits, K6, K8) and the
    plan defines (GAP-016): topics not drafted, requirements checked by rules only, requirements the Policy Agent did not
    check, and Guardrails findings an owner allowed."""
    case_id: str
    round: int
    review_pack_version: Version
    requirements: list[PackRequirement]
    rationales: dict[str, list[RationaleStep]]
    open_questions: list[PackQuestion]
    policy_marks: list[PolicyMark]
    critic_notes: list[CriticNote]
    unverified: list[Unverified]
    pending_estimates: list[str]
    feedback_resolution: list[FeedbackResolution]
    changes_since_last_round: Changes | None
    feedback_types: list[FeedbackType]
    not_drafted: list[str] = []
    rules_only: list[str] = []
    policy_unchecked: list[str] = []
    allowed_findings: list[AllowedFinding] = []


# --- K11 completion ------------------------------------------------------------------------------------------------
@spec_schema("reqagent.consolidation.consolidation_completed/1.1", f"{SPEC} K11 output, §6 output")
class CompletedAsSpecified(m.ConsolidationCompleted):
    """The spec's form adds `round`, and the final form (§6) has no provenance index and no open-item count."""
    round: int
    open_items: int | None = None
    provenance_key: str | None = None
