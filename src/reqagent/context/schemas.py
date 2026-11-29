"""Every record and message of the context layer and its memories (context-layer-spec.md §3-§7). Field names are the
spec's. Spec labels appear only here, for traceability: C1 case loader, C2 warm-up, C3 prepare, C4 extract items,
C5 organise topics, C6 task builder; L0 working memory, L1 case memory, L2 past data, L6 configuration.
The messages the orchestrator sends and receives (context.run, context.completed, agent_task...) are in
reqagent.core.messages and are used unchanged."""
import re
from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, Field, PrivateAttr, RootModel, field_validator

from reqagent.config.loader import DirectoryEntry, Glossary, NeedDef
from reqagent.core.envelope import Strict
from reqagent.core.messages import AgentTask
from reqagent.core.schema_registry import spec_schema
from reqagent.ingestion.schemas import Account, Metadata

Stage = Literal["plan", "pass_1", "pass_1_checked", "pass_2", "done"]  # working memory stages (plan GAP-017)


# --- C1 case loader ----------------------------------------------------------------------------
@spec_schema("reqagent.context.case_loaded/1.0", "context-layer-spec.md C1 output")
class CaseLoaded(Strict):
    event: Literal["case.loaded"]
    case_id: str
    package_id: str | None  # None in a revision round, where the parts are the reviewer's feedback
    new_case: bool
    parts_added: int
    parts_quarantined: int
    files: list[str]


# --- C2 warm-up ----------------------------------------------------------------------------------
class BriefParticipant(Strict):
    participant_id: str
    name: str
    org: str | None = None
    side: str | None = None
    role: str | None = None
    past_cases: int = 0


class BriefMeeting(Strict):
    meeting_id: str
    file: str
    sequence: int | None = None
    speaker_proposals: dict[str, str] = {}  # "SPEAKER_1": "pt_2b81d4 (0.71)"


class BriefFile(Strict):
    file: str
    kind: str
    duration: str | None = None
    parts: int


class KnownTerms(Strict):
    from_glossary: list[str]
    from_history: list[str]


class PolicyIndexEntry(Strict):
    policy_id: str
    version: str
    kind: str
    title: str


# --- L2 past data (read by exact keys in C2; written on approval, plan GAP-008) ------------------
@spec_schema("reqagent.context.past_data_query/1.0", "context-layer-spec.md Past data (L2) input")
class PastDataQuery(Strict):
    account_id: str | None
    participant_ids: list[str] = []
    product_area: str | None


class PastRecord(Strict):
    record_id: str  # "<case_id>:<req_id | feedback_id | question_id>"
    case_id: str
    review_id: str
    account_id: str | None = None
    product_area: str | None = None
    participant_ids: list[str] = []  # the case's participants: history is also looked up by participant
    approved_at: datetime


class PastRequirement(PastRecord):
    req_id: str
    statement: str
    type: str | None = None
    source_part_ids: list[str] = []


class PastDecision(PastRecord):
    feedback_id: str
    type: str  # the review feedback type: edit, remove, accept_flag, missing_or_wrong, add
    about: dict[str, str]
    text: str


class PastAnswer(PastRecord):
    question_id: str
    question: str
    answer: str


class PastTerm(PastRecord):
    """A term whose meaning research found and the approved case relied on: known in later cases."""
    term: str
    meaning: str | None = None


class PastOpenQuestion(PastRecord):
    """An open question no reviewer answered before approval: a carried-over topic in later cases."""
    question_id: str
    question: str
    source_part_ids: list[str] = []


@spec_schema("reqagent.context.past_data_result/1.0", "context-layer-spec.md Past data (L2) output")
class PastDataResult(Strict):
    previous_cases: list[str] = []
    approved_requirements: list[PastRequirement] = []
    decisions: list[PastDecision] = []
    open_questions: list[dict] = []
    known_terms: list[str] = []
    participant_profiles: list[dict] = []


class History(Strict):
    previous_cases: list[str] = []
    approved_requirements: list[PastRequirement] = []
    decisions: list[PastDecision] = []
    open_questions: list[dict] = []


# --- C5 organise topics (defined before the brief, which carries seeded topics) -----------------
class Note(Strict):
    """A numbered note citing the IDs it relies on."""  # shown to the model (as "Note"); spec: a structured thought, §4.3
    n: int
    thought: str = Field(validation_alias=AliasChoices("note", "thought"))
    refs: list[str]


class EvidenceTrail(Strict):
    """Numbered notes and a one-line conclusion."""  # shown to the model (as "EvidenceTrail"); spec: §4.3 structured reasoning
    steps: list[Note]
    conclusion: str | None = None


Thought, Reasoning = Note, EvidenceTrail  # the spec's names (§4.3), used by the code


class Member(Strict):
    item_id: str
    quote: str


class Need(Strict):
    need_id: str
    need: str
    inputs: dict[str, str]
    from_item: str
    after: str | None = None


class Conflict(Strict):
    between: list[str] = Field(min_length=2, max_length=2)
    note: str


class Topic(Strict):
    topic_id: str
    label: str  # a name for people; never evidence, never saved to past data
    members: list[Member]
    needs: list[Need] = []
    conflicts: list[Conflict] = []
    status: Literal["open", "resolved_in_case", "carried_over"]
    resolved_by: Member | None = None
    confidence: float = Field(ge=0, le=1)
    reasoning_steps: list[Thought] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))  # the Brain's thoughts behind the grouping, each need, conflict and resolved_in_case


@spec_schema("reqagent.context.case_brief/1.0", "context-layer-spec.md C2 output")
class CaseBrief(Strict):
    case_id: str
    playbook: str
    account: Account | None = None
    product_area: str | None = None
    participants: list[BriefParticipant] = []
    meetings: list[BriefMeeting] = []
    files: list[BriefFile] = []
    known_terms: KnownTerms
    history: History
    policy_index: list[PolicyIndexEntry]
    seeded_topics: list[Topic] = []
    notes: list[str] = []
    round: int = 1  # the only field a revision round changes (§7.2)


@spec_schema("reqagent.context.case_warmed/1.0", "context-layer-spec.md C2 output event")
class CaseWarmed(Strict):
    event: Literal["case.warmed"]
    case_id: str
    seeded_topics: int


# --- C3 prepare ----------------------------------------------------------------------------------
def expand_range(v):
    """'part_4be1c09d_e1_0001..0050' stands for the full list of part IDs (§3 C3)."""
    if not isinstance(v, str):
        return v
    m = re.fullmatch(r"(.+_)(\d+)\.\.(\d+)", v)
    if not m:
        raise ValueError(f"not a part ID range: {v!r}")
    head, first, last = m.groups()
    return [f"{head}{n:0{len(first)}d}" for n in range(int(first), int(last) + 1)]


class Window(Strict):
    window_id: str
    file: str
    part_ids: list[str]
    context_part_ids: list[str] | None = None

    @field_validator("part_ids", "context_part_ids", mode="before")
    @classmethod
    def _ranges(cls, v):
        return expand_range(v)


class Duplicate(Strict):
    part_id: str
    duplicate_of: str


class Noise(Strict):
    part_id: str
    rule: str


class Excluded(Strict):
    duplicates: list[Duplicate] = []
    noise: list[Noise] = []
    quarantined: list[str] = []


class Signal(Strict):
    part_id: str
    type: Literal["entity_id", "past_reference", "unknown_term"]
    value: str
    rule: str


@spec_schema("reqagent.context.window_plan/1.0", "context-layer-spec.md C3 output")
class WindowPlan(Strict):
    case_id: str
    windows: list[Window]
    window_count: int
    excluded: Excluded
    signals: list[Signal]


# --- C4 extract items ----------------------------------------------------------------------------
class PartSignal(Strict):
    type: str
    value: str


class BrainPart(Strict):
    part_id: str
    signals: list[PartSignal] = []
    llm_content: list[dict]


class BrainWindow(Strict):
    window_id: str
    file: str
    context_parts: list[BrainPart] = []
    parts: list[BrainPart]


@spec_schema("reqagent.context.extract_input/1.0", "context-layer-spec.md C4 input")
class ExtractInput(Strict):
    case_brief: CaseBrief
    kinds: list[str]
    need_catalogue: list[NeedDef]
    window: BrainWindow


class PartResult(Strict):
    part_id: str
    kind: str
    item_ids: list[str]


class PassOneItem(Strict):
    item_id: str
    part_ids: list[str]
    quote: str  # exact words from the part
    kind: str  # checked by code against the configured kinds
    need: str | None  # checked by code against the need catalogue
    inputs: dict[str, str]  # copied values, checked word for word
    confidence: float = Field(ge=0, le=1)
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))  # only on items that raise a need


@spec_schema("reqagent.context.extract_output/1.0", "context-layer-spec.md C4 output")
class ExtractOutput(Strict):
    window_id: str
    part_results: list[PartResult]
    items: list[PassOneItem]
    reasoning: Reasoning | None = None  # only for items that raise a need


@spec_schema("reqagent.context.items/1.0", "context-layer-spec.md C4: checked items in working memory")
class Items(RootModel[list[PassOneItem]]):
    pass


# --- C5 organise topics: input and output ---------------------------------------------------------
class ItemSummary(Strict):
    """An item as C5 sees it: its quote, not the full part text."""
    item_id: str
    quote: str
    kind: str
    need: str | None
    inputs: dict[str, str]


@spec_schema("reqagent.context.organise_input/1.0", "context-layer-spec.md C5 input")
class OrganiseInput(Strict):
    case_brief: CaseBrief
    need_catalogue: list[NeedDef]
    seeded_topics: list[Topic]
    items: list[ItemSummary]


@spec_schema("reqagent.context.organise_output/1.0", "context-layer-spec.md C5 output")
class OrganiseOutput(Strict):
    topics: list[Topic]
    noise_item_ids: list[str] = []


# --- C6 task builder: the dispatch record kept in case memory ----------------------------------------
class TriggeredBy(Strict):
    item_id: str
    part_id: str
    quote: str


class DispatchLine(Strict):
    task_id: str
    topic_id: str
    need_id: str
    topic_label: str
    triggered_by: TriggeredBy
    need: str
    inputs: dict[str, str]
    why: str
    agent: str
    evidence_part_ids: list[str] | None = None
    depends_on: list[str]
    status: Literal["ready", "waiting"]


class OpenQuestion(Strict):
    question_id: str
    topic_id: str
    topic_label: str
    triggered_by: TriggeredBy
    why: str


class NoAction(Strict):
    feedback_id: str
    reason: str


@spec_schema("reqagent.context.dispatch/1.0", "context-layer-spec.md C6 output, §6.2 message 1")
class DispatchRecord(Strict):
    dispatch_id: str
    case_id: str
    created_at: datetime | None = None
    first_run: bool | None = None
    l6_version: str | None = None
    tasks: list[DispatchLine]
    open_questions: list[OpenQuestion]
    reopened_topics: list[str] = []  # revision rounds (§7.4)
    no_action: list[NoAction] = []  # revision rounds: feedback that produced no item (§7.3), "not_addressed"
    summary: dict[str, int | list[str]]


class RevisionTaskLine(Strict):
    task_id: str
    topic_id: str
    need_id: str
    agent: str
    triggered_by: TriggeredBy
    depends_on: list[str]
    status: Literal["ready", "waiting"]


class RevisionDispatch(Strict):
    dispatch_id: str
    tasks: list[RevisionTaskLine]
    open_questions: list[OpenQuestion]
    reopened_topics: list[str]
    no_action: list[NoAction]
    summary: dict[str, int]


@spec_schema("reqagent.context.revision_completed/1.0",
             "context-layer-spec.md §7.4. The orchestrator's message model (core ContextCompleted) cannot carry round, "
             "revision_id, action_id, reopened_topics or no_action; the context layer keeps them in its dispatch record")
class RevisionCompleted(Strict):
    event: Literal["context.completed"]
    run_id: str
    case_id: str
    round: int
    revision_id: str
    action_id: str
    dispatch: RevisionDispatch
    agent_tasks: list[AgentTask]


# --- L1 case memory ----------------------------------------------------------------------------
class StoredCase(Strict):
    """put_case: the case record in case memory (not the orchestrator's case record)."""
    case_id: str
    status: Literal["open"] = "open"
    created_from: str  # the first package
    classification: str
    metadata: Metadata | None = None
    packages: list[str]
    l6_version: str
    files: list[BriefFile] = []  # the file list warm-up reads from the case record (C2 inputs)


QUARANTINE = {"injection_suspected", "malicious_payload"}  # the ingestion layer's quarantine flags


class StoredPart(Strict):
    """put_parts: a part exactly as ingested (its source is the file name, as get_parts returns it), plus package_id and
    its index state. Review comments (§7.2) are the only parts not created by ingestion. The package's model policy is
    kept beside the part in case memory, not in it."""
    part_id: str
    kind: str
    source: str
    text: str | None
    media: dict | None = None
    locator: dict | None = None
    speaker: dict | None = None
    visibility: str = "visible"
    derived: bool = False
    flags: list[str] = []
    llm_content: list[dict]
    package_id: str | None = None
    index: dict | None = None  # {keyword, vector, index_version}
    _model_policy: str = PrivateAttr("external_allowed")

    @property
    def model_policy(self) -> str:
        return self._model_policy

    def with_policy(self, policy: str) -> "StoredPart":
        p = self.model_copy()
        p._model_policy = policy
        return p

    @property
    def quarantined(self) -> bool:
        return bool(QUARANTINE & set(self.flags))


@spec_schema("reqagent.context.get_parts/1.0", "context-layer-spec.md L1 get_parts")
class GetParts(Strict):
    op: Literal["get_parts"]
    case_id: str
    part_ids: list[str]


@spec_schema("reqagent.context.parts/1.0", "context-layer-spec.md L1 get_parts reply")
class Parts(Strict):
    parts: list[StoredPart]


@spec_schema("reqagent.context.get_case/1.0", "context-layer-spec.md §6.1 input 6")
class GetCase(Strict):
    op: Literal["get_case"]
    case_id: str


@spec_schema("reqagent.context.case_found/1.0", "context-layer-spec.md §6.1 input 6 reply")
class CaseFound(Strict):
    """When the case exists, get_case returns its record (StoredCase) instead."""
    found: Literal[False]


class ApprovedRecords(Strict):
    """write_approved and past data, on context.update (plan GAP-008)."""
    case_id: str
    review_id: str
    requirements: list[PastRequirement] = []
    decisions: list[PastDecision] = []
    answers: list[PastAnswer] = []
    terms: list[PastTerm] = []
    open_questions: list[PastOpenQuestion] = []


# --- L0 working memory ---------------------------------------------------------------------------
@spec_schema("reqagent.context.working_progress/1.0", "context-layer-spec.md L0 working memory")
class WorkingProgress(Strict):
    case_id: str
    stage: Stage
    windows: dict[Literal["total", "done", "failed"], int]
    items: dict[Literal["count", "dropped_by_checks"], int]
    checkpoint_at: datetime


# --- L6 configuration: the models are the configuration loader's own --------------------------------
spec_schema("reqagent.config.directory_entry/1.0", "context-layer-spec.md L6 agent directory")(DirectoryEntry)
spec_schema("reqagent.config.glossary/1.0", "context-layer-spec.md L6 glossary")(Glossary)
