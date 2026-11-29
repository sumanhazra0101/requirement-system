"""Every message and record of the ingestion layer (ingestion-layer-spec.md §3, §4, §7, §8). Field names are the spec's.
Hops 0-8 are the worked example's hop numbers. `package.ingested` itself is `reqagent.core.messages.PackageIngested`."""
import re
from datetime import datetime
from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from reqagent.core.envelope import Strict
from reqagent.core.schema_registry import spec_schema

Classification = Literal["public", "internal", "restricted"]
ModelPolicy = Literal["external_allowed", "local_only", "none"]
Side = Literal["customer", "internal", "partner"]
PartKind = Literal["text", "table", "image", "audio_clip", "video_clip", "unparsed"]
Visibility = Literal["visible", "hidden", "metadata"]
Flag = Literal["injection_suspected", "malicious_payload", "pii_tokenised", "pii_blurred", "low_confidence", "not_parsed"]
RejectReason = Literal["malware", "type_mismatch", "too_large", "no_consent", "unsupported",  # Gateway
                       "unsafe_content", "unreadable",  # adapter
                       "invalid_content"]  # Guardrails Service
TIME = r"^\d{2}:\d{2}:\d{2}\.\d{3}$"


# --- hop 0: upload form (§7) -----------------------------------------------------
class CalendarEvent(Strict):
    file: str
    event_id: str


@spec_schema("reqagent.ingest.upload_form/1.0", "ingestion-layer-spec.md §7 hop 0, §8.1")
class UploadForm(Strict):
    case_id: str | None = None
    classification: Classification
    consent_recording: bool
    consent_external_model: bool
    account_id: str | None = None
    product_area: str | None = None
    calendar_event: CalendarEvent | None = None
    files: list[str]


# --- hop 1: package_submission (§3) ---------------------------------------------
class Consent(Strict):
    recording_consent: bool
    external_model_allowed: bool


class Account(Strict):
    account_id: str
    company: str | None = None
    industry: str | None = None
    region: str | None = None


class Participant(Strict):
    participant_id: str | None = None  # set by the Gateway
    name: str
    email: str | None = None
    org: str | None = None
    side: Side | None = None
    role: str | None = None
    source: Literal["crm", "calendar", "form"] | None = None


class MeetingInfo(Strict):
    """A recording's meeting, as submitted: participants are emails matching metadata.participants."""
    meeting_id: str
    series_id: str | None = None
    sequence: int | None = None
    title: str | None = None
    scheduled_at: datetime | None = None
    platform: str | None = None
    participants: list[str] = []


class Meeting(Strict):
    """A recording's meeting after the Gateway: participants are IDs."""
    meeting_id: str
    file: str
    series_id: str | None = None
    sequence: int | None = None
    title: str | None = None
    scheduled_at: datetime | None = None
    platform: str | None = None
    participant_ids: list[str] = []


class Metadata(Strict):
    account: Account | None = None
    case_type: str | None = None
    product_area: str | None = None
    participants: list[Participant] = []
    meetings: list[Meeting] = []  # filled by the Gateway


class FileEntry(Strict):
    file_name: str = Field(min_length=1)
    declared_type: str
    size_bytes: int = Field(ge=0)
    source_uri: str | None = None
    author: str | None = None
    created_at: datetime | None = None
    meeting: MeetingInfo | None = None


@spec_schema("reqagent.ingest.package_submission/1.0", "ingestion-layer-spec.md §3, §7 hop 1")
class PackageSubmission(Strict):
    package_id: str | None = None  # set by the client; empty means the Gateway allocates one (D6)
    case_id: str | None = None  # empty means a new case (D7)
    source: Literal["email", "crm", "drive", "upload"]
    submitted_by: str = Field(min_length=1)
    submitted_at: datetime
    consent: Consent
    classification: Classification
    metadata: Metadata | None = None
    files: list[FileEntry] = Field(min_length=1)


# --- hop 2: registered_package and work_item (§8.2) -------------------------------
class Header(Strict):
    """The input header, checked and normalised, with the model_policy the Gateway set."""
    source: Literal["email", "crm", "drive", "upload"]
    submitted_by: str
    submitted_at: datetime
    consent: Consent
    classification: Classification
    model_policy: ModelPolicy
    metadata: Metadata | None = None


class RegisteredFile(Strict):
    artifact_id: str
    file_name: str
    detected_type: str
    adapter: str | None
    staging_key: str | None
    malware_scan: Literal["clean", "flagged", "not_scanned"]
    duplicate_of: str | None = None  # set: the same bytes are already in the case, so the file is skipped
    verdict: Literal["pass", "reject"]


@spec_schema("reqagent.ingest.registered_package/1.0", "ingestion-layer-spec.md §7 hop 2, §8.2")
class RegisteredPackage(Strict):
    package_id: str
    case_id: str
    header: Header
    package_verdict: Literal["continue", "reject"]
    files: list[RegisteredFile]


class HintParticipant(Strict):
    participant_id: str
    name: str
    org: str | None = None
    side: Side | None = None
    role: str | None = None


class Hints(Strict):
    meeting_id: str | None = None
    participants: list[HintParticipant] = []


@spec_schema("reqagent.ingest.work_item/1.0", "ingestion-layer-spec.md §7 hop 2, §8.2")
class WorkItem(Strict):
    artifact_id: str
    file_name: str
    detected_type: str
    adapter: str
    staging_key: str
    classification: Classification
    model_policy: ModelPolicy
    hints: Hints | None = None


# --- locators (§4 "Locator formats"): one variant per adapter family --------------
class TextLocator(Strict):
    heading_path: list[str] = []
    line_start: int
    line_end: int


class DocLocator(Strict):
    """PDF and Office: a page, sheet or slide; `section` is a heading path or a cell range. A Word document has no
    pages, so its locator may give only the section."""
    page: int | None = None
    sheet: str | None = None
    slide: int | None = None
    section: str | None = None
    line_start: int | None = None
    line_end: int | None = None
    region: list[float] | None = None

    @model_validator(mode="after")
    def _where(self):
        where = sum(x is not None for x in (self.page, self.sheet, self.slide))
        if where > 1 or (where == 0 and self.section is None):
            raise ValueError("a document locator names one page, sheet or slide, or a section")
        return self


class EmailLocator(Strict):
    message_id: str
    part: str  # "body", "headers", "quoted_reply", "signature" or an attachment name


class ChatLocator(Strict):
    channel: str
    message_id: str
    thread_id: str | None = None
    author: str | None = None
    sent_at: datetime | None = None


class TimeLocator(Strict):
    start: str = Field(pattern=TIME)
    end: str = Field(pattern=TIME)


class FrameLocator(Strict):
    frame_at: str = Field(pattern=TIME)


class ImageLocator(Strict):
    region: Literal["whole"] | list[float]


Locator = TextLocator | DocLocator | EmailLocator | ChatLocator | TimeLocator | FrameLocator | ImageLocator
LOCATORS_FOR_KIND: dict[str, tuple[type, ...]] = {
    "text": (TextLocator, DocLocator, EmailLocator, ChatLocator),
    "table": (TextLocator, DocLocator, EmailLocator),
    "image": (ImageLocator, FrameLocator, DocLocator, EmailLocator),
    "audio_clip": (TimeLocator,),
    "video_clip": (TimeLocator,),
    "unparsed": (TextLocator, DocLocator, EmailLocator, ChatLocator, TimeLocator, FrameLocator, ImageLocator),
}


# --- hop 3a/3b: adapter_result and file_rejection (§8.3) ---------------------------
class Media(Strict):
    ref: str  # artifact:<artifact_id> or derived:<part_id>.<ext>
    mime: str


class Gap(Strict):
    model_config = ConfigDict(extra="forbid", validate_by_name=True, serialize_by_alias=True)

    from_: str | int = Field(alias="from")
    to: str | int
    reason: str


class AdapterCoverage(Strict):
    unit: str
    expected: int | None  # None: the adapter cannot say what the file contains (§5: treated as incomplete)
    covered: int
    gaps: list[Gap] = []


class SpeakerProposal(Strict):
    participant_id: str
    confidence: float


class Block(Strict):
    block_no: int
    kind: PartKind
    text: str | None = None
    media: Media | None = None
    locator: Locator
    speaker_label: str | None = None
    speaker_proposal: SpeakerProposal | None = None
    visibility: Visibility = "visible"
    confidence: float | None = None


@spec_schema("reqagent.ingest.adapter_result/1.0", "ingestion-layer-spec.md §7 hop 3a, §8.3")
class AdapterResult(Strict):
    artifact_id: str
    adapter: str  # name@version
    method: Literal["parser", "ocr", "transcription"]
    model: str | None = None
    quality: dict[str, float] = {}
    coverage: AdapterCoverage
    cross_checks: list[str] = []
    blocks: list[Block]
    embedded: list[tuple[str, bytes]] = Field(default=[], exclude=True)  # files sent back to the Gateway: (name, bytes)


spec_schema("reqagent.ingest.block/1.0", "ingestion-layer-spec.md §7 hop 3a (one block)")(Block)


@spec_schema("reqagent.ingest.file_rejection/1.0", "ingestion-layer-spec.md §7 hop 3b, §8.7")
class FileRejection(Strict):
    artifact_id: str
    file_name: str
    reason: RejectReason
    detail: str
    raised_by: str


# --- hop 4/5: file_record and its parts (§4) ----------------------------------------
class TextItem(Strict):
    type: Literal["text"]
    text: str


class ImageItem(Strict):
    type: Literal["image"]
    ref: str
    mime: str


class Speaker(Strict):
    label: str
    proposed_participant: str | None = None
    org: str | None = None
    side: Side | None = None
    role: str | None = None
    confidence: float | None = None
    status: Literal["proposed"] = "proposed"


class Part(Strict):
    part_id: str = Field(pattern=r"^part_[0-9a-z]{8}_e\d+_\d{4,}$")
    kind: PartKind
    text: str | None
    media: Media | None
    locator: Locator
    speaker: Speaker | None = None
    visibility: Visibility
    derived: bool
    flags: list[Flag]
    llm_content: list[TextItem | ImageItem] = Field(min_length=1)

    @model_validator(mode="after")
    def _shape(self):
        if not isinstance(self.locator, LOCATORS_FOR_KIND[self.kind]):
            raise ValueError(f"locator {type(self.locator).__name__} does not fit a {self.kind} part")
        texts = [i for i in self.llm_content if isinstance(i, TextItem)]
        if len(texts) != 1 or not isinstance(self.llm_content[0], TextItem):
            raise ValueError("llm_content has exactly one text item, first")
        if not texts[0].text.startswith(f'<part id="{self.part_id}" kind="{self.kind}" '):
            raise ValueError("the text item's part tag names another part")
        if any(isinstance(i, ImageItem) for i in self.llm_content) and self.kind != "image":
            raise ValueError("only image parts carry an image item")
        return self


class Extraction(Strict):
    method: Literal["parser", "ocr", "transcription"]
    adapter: str
    model: str | None = None
    extraction_version: str
    quality: dict[str, float] = {}
    cross_checks: list[str] = []


class Coverage(AdapterCoverage):
    unexplained_gaps: int
    unparsed_parts: int
    complete: bool


class BufferFinding(Strict):
    utf8: bool
    chars: int
    max_chars: int
    chars_per_kb: float


class Detection(Strict):
    part_id: str
    rule: str
    detector: str
    score: float


class VisionFinding(Strict):
    checked: bool
    model: str | None = None
    findings: list[dict] = []


class Findings(Strict):
    buffer: BufferFinding
    injection: list[Detection] = []
    jailbreak: list[Detection] = []
    malicious_payload: list[Detection] = []
    vision: VisionFinding | None = None
    pii_tokens_created: int = 0


class Guardrails(Strict):
    verdict: Literal["pass", "pass_with_quarantine", "reject"]
    checked_by: str
    checked_at: datetime
    findings: Findings


@spec_schema("reqagent.ingest.file_record/1.0", "ingestion-layer-spec.md §4 per-file record, §7 hops 4 and 5")
class FileRecord(Strict):
    artifact_id: str
    file_name: str
    detected_type: str
    status: Literal["accepted", "quarantined", "rejected"]
    extraction: Extraction
    coverage: Coverage
    original_key: str | None
    record_key: str | None
    render_version: str
    guardrails: Guardrails | None
    parts: list[Part]


@spec_schema("reqagent.ingest.buffer_check/1.0", "ingestion-layer-spec.md §7 hop 5: what the buffer check sets on a record")
class BufferCheck(Strict):
    guardrails: Guardrails
    parts: list[Part]


@spec_schema("reqagent.ingest.vault_entry/1.0", "ingestion-layer-spec.md §7 hop 5 (vault write), §8.2")
class VaultEntry(Strict):
    token: str = Field(pattern=r"^<[A-Z]+:[a-z]+_[0-9a-f]{6,}>$")
    kind: Literal["email", "person", "phone"]
    value: str
    case_id: str
    classification: Classification
    created_at: datetime


# --- hop 6: manifest (§4) ---------------------------------------------------------
class Counts(Strict):
    accepted: int
    quarantined: int
    rejected: int
    incomplete_coverage: int


class ManifestFile(Strict):
    artifact_id: str
    file_name: str
    status: Literal["accepted", "quarantined", "rejected"]
    coverage_complete: bool | None = None
    record_key: str | None = None
    reason: RejectReason | None = None


@spec_schema("reqagent.ingest.manifest/1.0", "ingestion-layer-spec.md §4 package manifest, §7 hop 6")
class Manifest(Strict):
    package_id: str
    case_id: str
    status: Literal["accepted", "partial", "rejected"]
    header: Header
    counts: Counts
    files: list[ManifestFile]
    storage: str
    ingested_at: datetime
    pipeline_version: str


def event_status(manifest_status: str) -> Literal["complete", "partial"]:
    """package.ingested says `complete` where the manifest says `accepted` (messages.PackageIngested). A fully
    rejected package sends no event at all (plan decision D9)."""
    if manifest_status == "rejected":
        raise ValueError("a fully rejected package sends no package.ingested (D9)")
    return "complete" if manifest_status == "accepted" else "partial"


# --- hop 8: rejection report and audit entry (§4, §8.7) -------------------------------
class RejectedFile(Strict):
    file_name: str
    reason: RejectReason
    message: str


@spec_schema("reqagent.ingest.rejection_report/1.0", "ingestion-layer-spec.md §4 rejection report, §7 hop 8")
class RejectionReport(Strict):
    package_id: str
    case_id: str
    rejected: list[RejectedFile]


@spec_schema("reqagent.ingest.audit_entry/1.0", "ingestion-layer-spec.md §7 hop 8, §8.7")
class AuditEntry(Strict):
    event: Literal["file.rejected"]
    package_id: str
    case_id: str
    artifact_id: str
    reason: RejectReason
    detail: str
    raised_by: str
    at: datetime


TOKEN_RE = re.compile(r"<(?:EMAIL|PERSON|PHONE):[a-z]+_[0-9a-f]{6,}>")
