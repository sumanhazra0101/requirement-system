"""Upload to S3 and Reject package (ingestion-layer-spec.md §4, §8.6, §8.7; plan decision D9).

Originals and guarded records are written first, the manifest last: a package without a manifest is incomplete and
is retried. Every write is idempotent per package and artifact, so a resend after a crash completes the package. A
package with no accepted file gets no manifest and no event, only its rejection report and audit entries."""
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.envelope import Envelope
from reqagent.ingestion.gateway import Registration
from reqagent.ingestion.schemas import (AuditEntry, Counts, FileRecord, FileRejection, Manifest, ManifestFile, RegisteredPackage,
                                        RejectedFile, RejectionReport, event_status)
from reqagent.ingestion.to_buffer import QUARANTINE
from reqagent.stores.objects import ObjectStore

VERSION = "1.0.0"
PRODUCED_BY = f"upload_s3@{VERSION}"
FIX = {"xlsm": ("spreadsheet", ".xlsx"), "docm": ("document", ".docx"), "pptm": ("presentation", ".pptx")}


def rejection_report_key(case_id: str, package_id: str) -> str:
    # ponytail: belongs in reqagent.core.ids with the other keys; built here because that module is not this task's
    return ids.manifest_key(case_id, package_id).removesuffix("manifest.json") + "rejection_report.json"


def message(r: FileRejection) -> str:
    """What the submitter can do about it (§4 rejection report)."""
    ext = r.file_name.rsplit(".", 1)[-1].lower()
    if r.reason == "unsafe_content" and "VBA" in r.detail:
        kind, fix = FIX.get(ext, ("file", "a format without macros"))
        return f"This {kind} contains macros. Save it as {fix} without macros and upload it again."
    return {
        "malware": "The malware scan flagged this file. It has been isolated for the security team; do not send it again.",
        "type_mismatch": f"The file's content does not match its type ({r.detail}). Send it with its real type.",
        "too_large": f"The file is over the limit ({r.detail}). Split it or send a smaller version.",
        "no_consent": "Recording consent is missing. Confirm consent for the recording and send the package again.",
        "unsupported": f"This type of file is not supported ({r.detail}). Send it as PDF, Office, text, email, image, audio or video.",
        "unsafe_content": f"The file failed a safety check ({r.detail}). Remove that content and send it again.",
        "unreadable": "The file could not be read: it may be damaged or password-protected. Send an unlocked copy.",
        "invalid_content": f"The file's content failed the buffer check ({r.detail}). Send a readable copy.",
    }[r.reason]


def _ext(name: str) -> str:
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return ext if re.fullmatch(r"[a-z0-9]{1,8}", ext) else "bin"


@dataclass
class IngestResult:
    status: str  # accepted | partial | rejected; accepted without a manifest when every file was a duplicate
    case_id: str
    package_id: str
    trace_id: str
    registered: RegisteredPackage
    rejections: list[FileRejection]
    manifest: Manifest | None
    event: Envelope | None  # package.ingested, sent to the orchestrator
    report: RejectionReport | None
    rejected_event: m.PackageRejected | None  # D9: a fully rejected package; kept for audit, never sent

    def to_json(self) -> dict:
        dump = lambda x: x.model_dump(mode="json", by_alias=True) if x is not None else None  # noqa: E731
        return {"status": self.status, "case_id": self.case_id, "package_id": self.package_id, "trace_id": self.trace_id,
                "registered": dump(self.registered), "rejections": [dump(r) for r in self.rejections], "manifest": dump(self.manifest),
                "event": dump(self.event), "report": dump(self.report), "rejected_event": dump(self.rejected_event)}

    @classmethod
    def from_json(cls, d: dict) -> "IngestResult":
        load = lambda model, x: model.model_validate(x) if x is not None else None  # noqa: E731
        return cls(d["status"], d["case_id"], d["package_id"], d["trace_id"], RegisteredPackage.model_validate(d["registered"]),
                   [FileRejection.model_validate(r) for r in d["rejections"]], load(Manifest, d["manifest"]), load(Envelope, d["event"]),
                   load(RejectionReport, d["report"]), load(m.PackageRejected, d["rejected_event"]))


class PackageStore:
    def __init__(self, pool, store: ObjectStore, settings: dict):
        self.pool, self.store, self.settings = pool, store, settings

    def finished(self, package_id: str) -> IngestResult | None:
        with self.pool.connection() as conn:
            row = conn.execute("SELECT result FROM app.ingest_packages WHERE package_id = %s AND status IS NOT NULL", (package_id,)).fetchone()
        return IngestResult.from_json(row[0]) if row else None

    def audit(self, case_id: str) -> list[AuditEntry]:
        with self.pool.connection() as conn:
            rows = conn.execute("SELECT entry FROM app.ingest_audit WHERE case_id = %s ORDER BY audit_id", (case_id,)).fetchall()
        return [AuditEntry.model_validate(r[0]) for r in rows]

    def _once(self, key: str, data: bytes) -> None:
        """Write unless an earlier attempt already did (its bytes may differ only in timestamps)."""
        if not self.store.exists(key):
            self.store.put(key, data)

    def finish(self, reg: Registration, records: list[FileRecord], emit) -> IngestResult:
        pkg = reg.package
        case, package = pkg.case_id, pkg.package_id
        prefix = ids.manifest_key(case, package).removesuffix("manifest.json")
        rejected = {r.artifact_id: r for r in reg.rejections}
        by_artifact = {r.artifact_id: r for r in records}
        lines, stored = [], []
        for f in pkg.files:
            if f.duplicate_of:  # skipped: the case already holds these bytes; the registered package records where
                continue
            if f.artifact_id in rejected:
                lines.append(ManifestFile(artifact_id=f.artifact_id, file_name=f.file_name, status="rejected", reason=rejected[f.artifact_id].reason))
            elif rec := by_artifact.get(f.artifact_id):
                okey = ids.original_key(case, package, f.artifact_id, _ext(f.file_name))
                if self.store.exists(f.staging_key):
                    self.store.move(f.staging_key, okey)
                else:  # moved by an earlier attempt; write-once accepts the same bytes again
                    self.store.put(okey, reg.data[f.artifact_id])
                rec = rec.model_copy(update={"original_key": okey, "record_key": ids.record_key(f.artifact_id)})
                self._once(prefix + rec.record_key, rec.model_dump_json(by_alias=True).encode())
                for p in rec.parts:
                    if set(p.flags) & QUARANTINE:  # a copy for the security owner's review; the part also stays in the record
                        findings = [d.model_dump() for kind in ("injection", "jailbreak", "malicious_payload")
                                    for d in getattr(rec.guardrails.findings, kind) if d.part_id == p.part_id]
                        self._once(f"s3://reqagent-quarantine/{case}/{package}/{p.part_id}.json",
                                   json.dumps({"artifact_id": f.artifact_id, "part": p.model_dump(mode="json"), "findings": findings}).encode())
                stored.append(rec)
                lines.append(ManifestFile(artifact_id=f.artifact_id, file_name=f.file_name, status=rec.status,
                                          coverage_complete=rec.coverage.complete, record_key=rec.record_key))

        now = datetime.now(timezone.utc)
        report = None
        if reg.rejections:
            report = RejectionReport(package_id=package, case_id=case, rejected=[
                RejectedFile(file_name=r.file_name, reason=r.reason, message=message(r)) for r in reg.rejections])
            key = rejection_report_key(case, package)
            if self.store.exists(key):
                report = RejectionReport.model_validate_json(self.store.get(key))
            else:
                self.store.put(key, report.model_dump_json().encode())

        manifest = event = rejected_event = None
        if stored:
            status = "partial" if reg.rejections else "accepted"
            mkey = ids.manifest_key(case, package)
            if self.store.exists(mkey):  # an earlier attempt got this far: its manifest is the package
                manifest = Manifest.model_validate_json(self.store.get(mkey))
            else:
                manifest = Manifest(package_id=package, case_id=case, status=status, header=pkg.header,
                                    counts=Counts(accepted=sum(r.status == "accepted" for r in stored),
                                                  quarantined=sum(r.status == "quarantined" for r in stored),
                                                  rejected=len(reg.rejections), incomplete_coverage=sum(not r.coverage.complete for r in stored)),
                                    files=lines, storage=prefix, ingested_at=now, pipeline_version=self.settings["pipeline_version"])
                self.store.put(mkey, manifest.model_dump_json(by_alias=True).encode())  # the commit point
            body = m.PackageIngested(event="package.ingested", case_id=case, package_id=package, status=event_status(manifest.status),
                                     manifest_key=mkey, occurred_at=manifest.ingested_at)
            event = Envelope(schema="reqagent.ingest.package_ingested/1.0", trace_id=reg.trace_id, package_id=package, case_id=case,
                             message_id="msg-" + hashlib.sha256(f"{case}|{package}|package.ingested".encode()).hexdigest()[:8],
                             produced_by=PRODUCED_BY, produced_at=manifest.ingested_at, body=body.model_dump(mode="json"))
            emit(event)
        elif reg.rejections:
            rejected_event = m.PackageRejected(event="package.rejected", case_id=case, package_id=package,
                                               rejection_report_key=rejection_report_key(case, package), occurred_at=now)
        # Nothing stored and nothing rejected: every file was already in the case. Accepted, with nothing new to send.
        status = manifest.status if manifest else "rejected" if reg.rejections else "accepted"
        result = IngestResult(status, case, package, reg.trace_id, pkg, reg.rejections, manifest, event, report, rejected_event)
        self._done(result, reg, stored, now)
        return result

    def _done(self, result: IngestResult, reg: Registration, stored: list[FileRecord], now: datetime) -> None:
        """Record the result once, with the audit entries and the files the case now holds."""
        with self.pool.connection() as conn, conn.transaction():
            first = conn.execute("""UPDATE app.ingest_packages SET status = %s, result = %s, finished_at = now()
                                    WHERE package_id = %s AND status IS NULL RETURNING package_id""",
                                 (result.status, Jsonb(result.to_json()), result.package_id)).fetchone()
            if not first:
                return
            for r in reg.rejections:
                entry = AuditEntry(event="file.rejected", package_id=result.package_id, case_id=result.case_id, artifact_id=r.artifact_id,
                                   reason=r.reason, detail=r.detail, raised_by=r.raised_by, at=now)
                conn.execute("INSERT INTO app.ingest_audit (case_id, package_id, entry) VALUES (%s,%s,%s)",
                             (result.case_id, result.package_id, Jsonb(entry.model_dump(mode="json"))))
            for rec in stored:
                name = next(f.file_name for f in reg.package.files if f.artifact_id == rec.artifact_id)
                conn.execute("INSERT INTO app.ingest_files (case_id, artifact_id, package_id, file_name) VALUES (%s,%s,%s,%s) "
                             "ON CONFLICT DO NOTHING", (result.case_id, rec.artifact_id, result.package_id, name))
