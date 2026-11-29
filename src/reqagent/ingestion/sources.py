"""Requirement Sources (ingestion-layer-spec.md §8.1): connectors that turn an item in a source system into a
`package_submission` plus the files' bytes. They fill what the source knows (source_uri, author, created_at, metadata)
and never parse content. Consent and classification come from the form or the source's settings; a connector never
assumes consent."""
import json
import mimetypes
import re
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses, parsedate_to_datetime
from pathlib import Path

from reqagent.config.loader import load_people
from reqagent.ingestion.gateway import ROOT
from reqagent.ingestion.schemas import PackageSubmission, UploadForm

NO_CONSENT = {"recording_consent": False, "external_model_allowed": False}


def _type(name: str) -> str:
    return mimetypes.guess_type(name)[0] or ("text/markdown" if name.endswith(".md") else "application/octet-stream")


def _entries(files: dict[str, bytes], extra: dict[str, dict] | None = None) -> list[dict]:
    return [{"file_name": n, "declared_type": _type(n), "size_bytes": len(b)} | (extra or {}).get(n, {}) for n, b in files.items()]


def _now(now):
    return (now or datetime.now(timezone.utc)).isoformat()


def upload(form: dict | UploadForm, files: dict[str, bytes], *, submitted_by: str, accounts: dict | None = None,
           calendar: dict | None = None, package_id: str | None = None, now: datetime | None = None, people=None):
    """The upload form (hop 0). `accounts` and `calendar` stand in for the CRM and calendar lookups."""
    form = UploadForm.model_validate(form)
    person = (people or load_people(ROOT / "config" / "people.yaml")).get(submitted_by)
    if person is None or "submitter" not in person.roles:
        raise PermissionError(f"{submitted_by} may not submit packages")
    if set(form.files) != set(files):
        raise ValueError("the form's files and the files sent differ")
    extra, participants = {}, []
    if form.calendar_event and (event := (calendar or {}).get(form.calendar_event.event_id)):
        people_on_call = event.get("participants", [])
        participants = [p | {"source": "calendar"} for p in people_on_call]
        extra[form.calendar_event.file] = {"meeting": {k: v for k, v in event.items() if k != "participants"}
                                           | {"participants": [p["email"] for p in people_on_call if p.get("email")]}}
    account = (accounts or {}).get(form.account_id) or ({"account_id": form.account_id} if form.account_id else None)
    sub = {"package_id": package_id, "case_id": form.case_id, "source": "upload", "submitted_by": submitted_by, "submitted_at": _now(now),
           "consent": {"recording_consent": form.consent_recording, "external_model_allowed": form.consent_external_model},
           "classification": form.classification, "files": _entries(files, extra),
           "metadata": {"account": account, "product_area": form.product_area, "participants": participants}}
    return PackageSubmission.model_validate(sub), files


def folder(path: Path):
    """A folder with package.json (the header) and the files; used by the CLI and the dataset."""
    path = Path(path)
    header = json.loads((path / "package.json").read_text())
    listed = header.get("files") or [{"file_name": p.name} for p in sorted(path.iterdir()) if p.is_file() and p.name != "package.json"]
    files = {e["file_name"]: (path / e["file_name"]).read_bytes() for e in listed}
    header["files"] = [{"declared_type": _type(e["file_name"]), "size_bytes": len(files[e["file_name"]])} | e for e in listed]
    return PackageSubmission.model_validate(header), files


def email(data: bytes, *, submitted_by: str = "svc:source-email", case_id: str | None = None, classification: str = "internal",
          consent: dict | None = None, now: datetime | None = None):
    """An email: the message itself is the file; its attachments are found by the Email adapter and become files too."""
    msg = BytesParser(policy=policy.default).parsebytes(data)
    mid = (msg.get("Message-ID") or "").strip().strip("<>")
    sender = getaddresses([msg.get("From", "")])
    people = getaddresses([msg.get(h, "") for h in ("From", "To", "Cc")])
    slug = re.sub(r"[^a-z0-9]+", "_", (msg.get("Subject") or "message").lower()).strip("_") or "message"
    name = f"{slug}.eml"
    created = parsedate_to_datetime(msg["Date"]).isoformat() if msg.get("Date") else None
    sub = {"case_id": case_id, "source": "email", "submitted_by": submitted_by, "submitted_at": _now(now),
           "consent": consent or NO_CONSENT, "classification": classification,
           "metadata": {"participants": [{"name": n or a, "email": a} for n, a in people if a]},
           "files": [{"file_name": name, "declared_type": "message/rfc822", "size_bytes": len(data), "created_at": created,
                      "source_uri": f"email://{mid}" if mid else None, "author": sender[0][1] if sender else None}]}
    return PackageSubmission.model_validate(sub), {name: data}


def crm(record: dict, attachments: dict[str, bytes], *, submitted_by: str = "svc:source-crm", case_id: str | None = None,
        classification: str = "internal", consent: dict | None = None, now: datetime | None = None):
    """A CRM record: its notes become one Markdown file, its attachments files of their own."""
    rid = record["record_id"]
    notes = "\n\n".join(f"## {n.get('author', 'unknown')}, {n.get('created_at', '')}\n\n{n['text']}" for n in record.get("notes", []))
    files = ({f"crm_notes_{rid}.md": f"# CRM record {rid}\n\n{notes}\n".encode()} if notes else {}) | attachments
    extra = {a["file_name"]: {"source_uri": a.get("source_uri")} for a in record.get("attachments", [])}
    extra[f"crm_notes_{rid}.md"] = {"source_uri": f"crm://{rid}/notes"}
    sub = {"case_id": case_id, "source": "crm", "submitted_by": submitted_by, "submitted_at": _now(now), "consent": consent or NO_CONSENT,
           "classification": classification, "files": _entries(files, extra),
           "metadata": {"account": record.get("account"), "case_type": record.get("case_type"), "product_area": record.get("product_area")}}
    return PackageSubmission.model_validate(sub), files


def drive(listing: list[dict], *, root: Path, submitted_by: str = "svc:source-drive", case_id: str | None = None,
          classification: str = "internal", consent: dict | None = None, now: datetime | None = None):
    """Drive file IDs mapped to local files under `root` (the prototype's stand-in for the Drive API)."""
    root = Path(root).resolve()
    files, extra = {}, {}
    for item in listing:
        path = (root / item["path"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"{item['path']} is outside the drive folder")
        files[path.name] = path.read_bytes()
        extra[path.name] = {"source_uri": f"drive://{item['file_id']}"}
    sub = {"case_id": case_id, "source": "drive", "submitted_by": submitted_by, "submitted_at": _now(now), "consent": consent or NO_CONSENT,
           "classification": classification, "files": _entries(files, extra)}
    return PackageSubmission.model_validate(sub), files
