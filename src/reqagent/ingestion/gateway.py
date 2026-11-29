"""Gateway (ingestion-layer-spec.md §8.2): the single entry point. It decides who is submitting, what each file really is,
whether it may be parsed, which adapter handles it and which models may touch it. Rule-based only; no model is called.
Staging is part of it: every file it registers is written to the staging bucket first."""
import hashlib
import io
import json
import mimetypes
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from psycopg.types.json import Jsonb
from pydantic import ValidationError

from reqagent.config.loader import load_people
from reqagent.core import ids
from reqagent.ingestion import adapters
from reqagent.ingestion.schemas import (FileEntry, FileRejection, Header, HintParticipant, Hints, Meeting, Metadata,
                                        PackageSubmission, RegisteredFile, RegisteredPackage, WorkItem)
from reqagent.stores import records as rec
from reqagent.stores.objects import ObjectStore
from reqagent.stores.vault import Vault

VERSION = "1.0.0"
RAISED_BY = f"gateway@{VERSION}"
ROOT = Path(__file__).resolve().parents[3]
MB = 1024 * 1024
RECORDINGS = ("audio", "video")
PACKAGE_WIDE = ("malware", "no_consent")  # a file failing these rejects the whole package (§8.2 on failure)
FAMILY = {"text/plain": "text", "text/markdown": "text", "text/x-markdown": "text", "image/jpg": "image/jpeg",
          "audio/mp3": "audio/mpeg", "audio/x-wav": "audio/wav", "audio/wave": "audio/wav", "audio/vnd.wave": "audio/wav",
          "audio/x-m4a": "mp4", "audio/m4a": "mp4", "audio/mp4": "mp4", "video/mp4": "mp4",
          "application/x-zip-compressed": "application/zip", "application/x-zip": "application/zip"}


def load_settings() -> dict:
    return yaml.safe_load((ROOT / "config" / "ingestion.yaml").read_text())


class PackageRefused(ValueError):
    """The whole package is refused before any file is looked at: unknown submitter, no permission, invalid header."""


# --- type from the bytes ------------------------------------------------------------
def _zip_type(data: bytes) -> str:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
        if "[Content_Types].xml" not in names:
            return "application/zip"
        with z.open("[Content_Types].xml") as fh:
            types = fh.read(1_000_000)
    except (zipfile.BadZipFile, OSError, RuntimeError):
        return "application/zip"
    macro = b"macroEnabled" in types or any(n.lower().endswith("vbaproject.bin") for n in names)
    for prefix, plain, macro_type in (("word/", adapters.DOCX, adapters.DOCM), ("xl/", adapters.XLSX, adapters.XLSM),
                                      ("ppt/", adapters.PPTX, adapters.PPTM)):
        if any(n.startswith(prefix) for n in names):
            return macro_type if macro else plain
    return "application/zip"


def _is_email(text: str) -> bool:
    head = text.split("\n\n", 1)[0]
    fields = {m.group(1).lower() for m in re.finditer(r"^([A-Za-z][A-Za-z-]*):", head, re.M)}
    return "from" in fields and bool(fields & {"subject", "date", "message-id", "to"})


def _is_json(data: bytes) -> bool:
    try:
        json.loads(data)
        return True
    except ValueError:
        return False


def _text_type(data: bytes, declared: str) -> str:
    text = data[:65536].decode("utf-8", errors="replace")
    if declared == "application/json":
        return declared if _is_json(data) else "text/plain"
    if declared == "message/rfc822":
        return declared if _is_email(text) else "text/plain"
    if declared.startswith("text/"):
        return "text/markdown" if "markdown" in declared else "text/plain"
    if _is_json(data):
        return "application/json"
    return "message/rfc822" if _is_email(text) else "text/plain"


def detect(data: bytes, declared: str) -> str:
    """The file's type from its bytes. The declared type only chooses between text types that bytes can't tell apart."""
    declared = declared.lower().strip()
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio/wav"
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return "audio/mpeg"
    if data[4:8] == b"ftyp":
        brand = data[8:12]
        return "audio/mp4" if brand.startswith(b"M4A") else "video/quicktime" if brand == b"qt  " else "video/mp4"
    if data[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        return _zip_type(data)
    if data[:2] == b"MZ":
        return "application/x-msdownload"
    if data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "application/x-ole-storage"  # legacy Office or Outlook .msg: no adapter on the prototype
    if b"\x00" not in data[:8192]:
        return _text_type(data, declared)
    return "application/octet-stream"


def mismatch(declared: str, detected: str) -> bool:
    declared, detected = declared.lower().strip(), detected.lower()
    if declared in ("", "application/octet-stream"):
        return False  # the client made no claim
    return FAMILY.get(declared, declared) != FAMILY.get(detected, detected)


def _duration_seconds(data: bytes) -> float | None:
    try:
        import av
    except ImportError:
        return None
    try:
        with av.open(io.BytesIO(data)) as c:
            return c.duration / 1_000_000 if c.duration else None
    except Exception:  # noqa: BLE001 - the adapter reports an unreadable recording
        return None


# --- registration ---------------------------------------------------------------------
@dataclass
class Registration:
    package: RegisteredPackage
    trace_id: str
    names: list[str]  # participants' real names, for the Guardrails Service's personal-data check; never stored
    work: list[WorkItem] = field(default_factory=list)
    rejections: list[FileRejection] = field(default_factory=list)
    data: dict[str, bytes] = field(default_factory=dict)  # artifact_id -> bytes
    hints: Hints | None = None
    meetings: dict[str, Meeting] = field(default_factory=dict)  # file name -> its meeting
    first_seen: dict[str, str] = field(default_factory=dict)  # artifact_id -> "<package_id>/<file_name>"
    depth: dict[str, int] = field(default_factory=dict)  # artifact_id -> how many containers it came out of


class Gateway:
    def __init__(self, pool, *, store: ObjectStore | None = None, vault: Vault | None = None, settings: dict | None = None,
                 people=None, scanner=None):
        self.pool = pool
        self.store = store or ObjectStore(pool)
        self.vault = vault or Vault(pool)
        self.settings = settings or load_settings()
        self.people = people or load_people(ROOT / "config" / "people.yaml")
        self.scanner = scanner  # data -> "clean" | "flagged"; None: no scanner, every file is not_scanned (GAP-015)

    def _sql(self, sql, args=()):
        with self.pool.connection() as conn:
            return conn.execute(sql, args).fetchone()

    def _allocate(self, seq: str, make, taken_sql: str) -> str:
        while True:
            value = make(self._sql(f"SELECT nextval('app.{seq}')")[0])
            if not self._sql(taken_sql, (value, value)):
                return value

    def _check_submitter(self, who: str) -> None:
        if who in self.settings["source_identities"]:
            return
        person = self.people.get(who)
        if person is None:
            raise PackageRefused(f"unknown submitter {who}")
        if "submitter" not in person.roles:
            raise PackageRefused(f"{who} does not hold the submitter role")

    def check_case(self, who: str, case_id: str) -> None:
        """Permission on the case: whoever submitted to it before, or a source service. A new case is anyone's."""
        # ponytail: the case's submitters are its members; add a member list when others must be let in
        if who in self.settings["source_identities"]:
            return
        with self.pool.connection() as conn:
            members = {r[0] for r in conn.execute("SELECT result->'registered'->'header'->>'submitted_by' FROM app.ingest_packages "
                                                  "WHERE case_id = %s", (case_id,)) if r[0]}
        if members and who not in members:
            raise PackageRefused(f"{who} has no permission on case {case_id}")

    def register(self, submission: dict | PackageSubmission, files: dict[str, bytes]) -> Registration:
        try:
            sub = PackageSubmission.model_validate(submission)
        except ValidationError as e:
            err = e.errors()[0]
            raise PackageRefused(f"invalid header: {'.'.join(map(str, err['loc']))}: {err['msg']}") from None
        self._check_submitter(sub.submitted_by)
        names = [e.file_name for e in sub.files]
        if len(set(names)) != len(names) or set(names) != set(files):
            raise PackageRefused("invalid header: the files listed and the files sent differ")

        earlier = self._sql("SELECT case_id, trace_id FROM app.ingest_packages WHERE package_id = %s", (sub.package_id,)) \
            if sub.package_id else None
        case_id = earlier[0] if earlier else sub.case_id or self._allocate(
            "case_seq", lambda n: ids.case_id(sub.submitted_at.year, n),
            "SELECT 1 FROM app.ingest_packages WHERE case_id = %s OR case_id = %s")  # ingestion alone allocates case IDs
        package_id = sub.package_id or self._allocate(
            "package_seq", lambda n: ids.package_id(sub.submitted_at.date(), n),
            "SELECT 1 FROM app.ingest_packages WHERE package_id = %s OR package_id = %s")
        self.check_case(sub.submitted_by, case_id)
        trace_id = earlier[1] if earlier else self._trace_id(case_id)
        with self.pool.connection() as conn:  # the submitter is recorded at once, so the case's permission holds from now on
            conn.execute("INSERT INTO app.ingest_packages (package_id, case_id, trace_id, result) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                         (package_id, case_id, trace_id, Jsonb({"registered": {"header": {"submitted_by": sub.submitted_by}}})))

        external = sub.consent.external_model_allowed
        policy = "none" if sub.classification == "restricted" else "external_allowed" if external else "local_only"
        metadata, hints = self._metadata(sub, case_id)
        header = Header(source=sub.source, submitted_by=sub.submitted_by, submitted_at=sub.submitted_at, consent=sub.consent,
                        classification=sub.classification, model_policy=policy, metadata=metadata)
        reg = Registration(RegisteredPackage(package_id=package_id, case_id=case_id, header=header, package_verdict="continue",
                                             files=[]), trace_id, [p.name for p in (sub.metadata.participants if sub.metadata else [])],
                           hints=hints, meetings={m.file: m for m in (metadata.meetings if metadata else [])})
        for entry in sub.files:
            self.add_file(reg, entry.file_name, files[entry.file_name], entry.declared_type, entry=entry)

        cause = next((r for r in reg.rejections if r.reason in PACKAGE_WIDE), None)
        if cause:
            reg.package.package_verdict = "reject"
            reg.work = []
            rejected = {r.artifact_id for r in reg.rejections}
            for f in reg.package.files:
                if f.verdict == "pass" and not f.duplicate_of:
                    f.verdict = "reject"
                    if f.artifact_id not in rejected:
                        reg.rejections.append(FileRejection(artifact_id=f.artifact_id, file_name=f.file_name, reason=cause.reason,
                                                            detail=f"rejected with the package: {cause.file_name} failed the {cause.reason} check",
                                                            raised_by=RAISED_BY))
        return reg

    def _trace_id(self, case_id: str) -> str:
        """Set for a case's first package and reused for every later one, so the whole case is one trace (§4)."""
        row = self._sql("SELECT trace_id FROM app.ingest_packages WHERE case_id = %s ORDER BY created_at LIMIT 1", (case_id,))
        if row:
            return row[0]
        case = rec.get_case(self.pool, case_id)
        return case["trace_id"] if case else ids.trace_id()

    def _metadata(self, sub: PackageSubmission, case_id: str) -> tuple[Metadata | None, Hints | None]:
        """Participant IDs and tokens instead of names and emails; each recording's meeting collected (§3)."""
        if sub.metadata is None:
            return None, None
        put = lambda value, kind: self.vault.put(value, kind, case_id=case_id, classification=sub.classification)  # noqa: E731
        people, by_email, hints = [], {}, []
        for p in sub.metadata.participants:
            pid = self.vault.participant_id(p.name)
            people.append(p.model_copy(update={"participant_id": pid, "name": put(p.name, "person"),
                                               "email": put(p.email, "email") if p.email else None}))
            if p.email:
                by_email[p.email.lower()] = pid
            hints.append(HintParticipant(participant_id=pid, name=p.name, org=p.org, side=p.side, role=p.role))
        meetings = [Meeting(meeting_id=e.meeting.meeting_id, file=e.file_name, series_id=e.meeting.series_id,
                            sequence=e.meeting.sequence, title=e.meeting.title, scheduled_at=e.meeting.scheduled_at,
                            platform=e.meeting.platform,
                            participant_ids=[by_email[x.lower()] for x in e.meeting.participants if x.lower() in by_email])
                    for e in sub.files if e.meeting]
        return sub.metadata.model_copy(update={"participants": people, "meetings": meetings}), Hints(participants=hints)

    def _duplicate_of(self, reg: Registration, artifact_id: str) -> str | None:
        if artifact_id in reg.first_seen:
            return reg.first_seen[artifact_id]
        row = self._sql("SELECT package_id, file_name FROM app.ingest_files WHERE case_id = %s AND artifact_id = %s AND package_id <> %s",
                        (reg.package.case_id, artifact_id, reg.package.package_id))
        return f"{row[0]}/{row[1]}" if row else None

    def add_file(self, reg: Registration, name: str, data: bytes, declared: str | None = None, *, entry: FileEntry | None = None,
                 depth: int = 0) -> RegisteredFile:
        """Register one file: a submitted one, or one an adapter sent back (a zip entry, an attachment, an embedded file)."""
        pkg = reg.package
        declared = declared or mimetypes.guess_type(name)[0] or "application/octet-stream"
        artifact_id = f"sha256:{hashlib.sha256(data).hexdigest()}"
        detected = detect(data, declared)
        adapter = adapters.for_type(detected)
        if dup := self._duplicate_of(reg, artifact_id):
            f = RegisteredFile(artifact_id=artifact_id, file_name=name, detected_type=detected, adapter=adapter, staging_key=None,
                               malware_scan="not_scanned", duplicate_of=dup, verdict="pass")
            pkg.files.append(f)
            return f
        reg.first_seen[artifact_id] = f"{pkg.package_id}/{name}"

        scan = self.scanner(data) if self.scanner else "not_scanned"
        reason, detail = None, ""
        limits = self.settings["adapters"].get(adapter or "", {})
        if scan == "flagged":
            reason, detail = "malware", "the malware scan flagged the file"
        elif mismatch(declared, detected):
            reason, detail = "type_mismatch", f"declared {declared}, but the bytes are {detected}"
        elif adapter is None:
            reason, detail = "unsupported", f"no adapter handles {detected}"
        elif len(data) > limits["max_mb"] * MB:
            reason, detail = "too_large", f"{len(data)} bytes; the {adapter} limit is {limits['max_mb']} MB"
        elif adapter in RECORDINGS:
            seconds = _duration_seconds(data)
            if seconds is not None and seconds > limits["max_seconds"]:
                reason, detail = "too_large", f"{seconds:.0f} s; the {adapter} limit is {limits['max_seconds']} s"
            elif not pkg.header.consent.recording_consent:
                reason, detail = "no_consent", "recording consent is missing"

        staging = ids.staging_key(pkg.package_id, artifact_id)
        self.store.put(staging, data)
        if reason == "malware":  # isolated for review (§8.7)
            dst = staging.replace(ids.STAGING, "s3://reqagent-security", 1)
            self.store.move(staging, dst)
            staging = dst
        f = RegisteredFile(artifact_id=artifact_id, file_name=name, detected_type=detected, adapter=adapter, staging_key=staging,
                           malware_scan=scan, verdict="reject" if reason else "pass")
        pkg.files.append(f)
        reg.data[artifact_id] = data
        reg.depth[artifact_id] = depth
        if reason:
            reg.rejections.append(FileRejection(artifact_id=artifact_id, file_name=name, reason=reason, detail=detail, raised_by=RAISED_BY))
        else:
            hints = None
            if adapter in RECORDINGS and reg.hints:
                meeting = reg.meetings.get(name)
                hints = reg.hints.model_copy(update={"meeting_id": meeting.meeting_id if meeting else None})
            reg.work.append(WorkItem(artifact_id=artifact_id, file_name=name, detected_type=detected, adapter=adapter, staging_key=staging,
                                     classification=pkg.header.classification, model_policy=pkg.header.model_policy, hints=hints))
        return f
