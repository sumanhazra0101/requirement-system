"""The Publisher (architecture-overview.md §4.11 steps 7e-7f, 11a-11b, 15a-15b; plan Task 11.1).

It runs as svc:publisher, the only writer of the document repository, and publishes every version: each round's draft,
the approved version and a closed case's final version. Publishing is for people; it is not a memory update.
- It reads the files it is sent and checks each one's content hash against the request.
- A draft and a closed version are published as they are, so their hash is the request's.
- An approved version is a new version, written from the approved draft without the draft watermark: status `approved`,
  the approval in the header (who, when, which round, from the review record), and so a hash of its own.
- Idempotent per document, version and destination: the same content again is a retry; other content under a taken
  version is refused (`version_exists`), never overwritten.

ponytail: the only destination is the document repository; the other destinations L6 may name for a case type (a wiki,
a shared drive) are listed as failed with `destination_not_configured` until one is built."""
import json
from datetime import datetime, timezone

import psycopg
from botocore.exceptions import BotoCoreError, ClientError

from reqagent.consolidation.render import json_doc, markdown, pdf
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.observability import tracing
from reqagent.publishing.repository import BUCKET, Repository, VersionTaken, file_key, url

SERVICE = "svc:publisher"
STATUS = {"draft": "draft", "approved": "approved", "closed": "closed_not_approved"}
DESTINATION = "document_repository"


class Refused(Exception):
    def __init__(self, reason: str, detail: str):
        super().__init__(detail)
        self.reason, self.detail = reason, detail


class RepositoryOnly:
    """svc:publisher's view of the object store: it reads what it is sent and writes only the repository (§4.11)."""

    def __init__(self, objects):
        self._objects = objects

    def get(self, key: str) -> bytes:
        return self._objects.get(key)

    def list(self, prefix: str) -> list[str]:
        """Only keys the store's metadata knows (S3 may hold leftovers the store never wrote)."""
        return [k for k in self._objects.list(prefix) if self._objects.meta(k)]

    def put(self, key: str, data: bytes) -> str:
        if not key.startswith(BUCKET):
            raise PermissionError(f"{SERVICE} writes only the document repository, not {key}")
        return self._objects.put(key, data, write_once=True)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Publisher:
    def __init__(self, pool, objects, *, clock=_now):
        self.repository = Repository(pool)
        self.store = RepositoryOnly(objects)
        self.clock = clock

    def publish(self, cmd: m.PublishRequest) -> m.PublishCompleted | m.PublishFailed:
        published, failed = [], []
        with tracing.span("publisher.publish", case_id=cmd.case_id, round=cmd.round, mode=cmd.mode) as span:
            try:
                for doc in cmd.documents:
                    for destination in cmd.destinations:
                        with tracing.span("publisher.document", case_id=cmd.case_id, kind=doc.kind, destination=destination) as one:
                            try:
                                if destination != DESTINATION:
                                    raise Refused("destination_not_configured", f"no destination {destination!r} is set up")
                                published.append(self._publish_one(cmd, doc))
                            except Refused as e:
                                one.fail(ReasonCode.tool_error)
                                failed.append({"kind": doc.kind, "version": doc.version, "destination": destination,
                                               "reason": e.reason, "detail": e.detail})
            except (ClientError, BotoCoreError, OSError, psycopg.Error) as e:
                span.fail(ReasonCode.tool_unavailable)
                return m.PublishFailed(event="publish.failed", case_id=cmd.case_id, round=cmd.round, mode=cmd.mode,
                                       reason=ReasonCode.tool_unavailable, detail=f"{type(e).__name__}: {e}", failed_at=self.clock())
            span.set(published=len(published), failed=len(failed))
        return m.PublishCompleted(event="publish.completed", case_id=cmd.case_id, round=cmd.round, mode=cmd.mode,
                                  published=published, failed=failed, published_at=self.clock())

    def _publish_one(self, cmd: m.PublishRequest, doc: m.DocumentToPublish) -> m.Published:
        source = self._read(doc)
        status = STATUS[cmd.mode]
        want = "draft" if cmd.mode == "approved" else status  # an approval is published from the approved draft
        if source["status"] != want or (isinstance(doc.version, int) and cmd.mode != "approved" and source["version"] != doc.version):
            raise Refused("wrong_version", f"{doc.key} is version {source['version']}, {source['status']}; asked for "
                                           f"version {doc.version}, {want}")
        approval = None
        if cmd.mode == "approved":
            approval = self._approval(cmd.case_id, cmd.round)
            new = source | {"version": doc.version, "status": status, "approval": approval}
            new["content_sha256"] = json_doc.content_hash(new)
            md = markdown.render(new)
            name = f"{doc.kind}_v{doc.version}"
            files = {"json": json.dumps(new, indent=2, ensure_ascii=False).encode(), "md": md.encode(), "pdf": pdf.render(md, new)}
            sha = new["content_sha256"]
        else:
            name = doc.key.rsplit("/", 1)[-1].removesuffix(".json")
            files = {"json": self.store.get(doc.key)} | {fmt: self.store.get(key) for fmt, key in doc.renditions.items()}
            sha = source["content_sha256"]
        if isinstance(doc.version, int):
            version = doc.version
        else:  # "final": the next version number, or the one a retry already published
            done = self.repository.find(doc.doc_id, status, sha)
            version = done.version if done else self.repository.next_version(doc.doc_id)
        stored = self.repository.version(doc.doc_id, version)
        if stored and stored.content_sha256 != sha:
            raise Refused("version_exists", f"{doc.doc_id} v{version} is already published with other content")
        keys = {fmt: file_key(cmd.case_id, doc.kind, version, f"{name}.{fmt}") for fmt in files}
        if not stored:
            for fmt, data in files.items():
                self.store.put(keys[fmt], data)
        entry = m.DocumentVersion(version=version, round=cmd.round, status=status, published_at=self.clock(), content_sha256=sha,
                                  url=url(cmd.case_id, doc.kind, version),
                                  approved_by_role=approval["approved_by_role"] if approval else None,
                                  approved_at=approval["approved_at"] if approval else None)
        try:
            stored = self.repository.add(doc_id=doc.doc_id, case_id=cmd.case_id, kind=doc.kind, title=source["title"],
                                         classification=cmd.classification, entry=entry, files=keys, published_by=SERVICE)
        except VersionTaken as e:
            raise Refused("version_exists", str(e)) from None
        return m.Published(kind=doc.kind, version=stored.version, status=status, destination=DESTINATION, url=stored.url,
                           content_sha256=stored.content_sha256)

    def _read(self, doc: m.DocumentToPublish) -> dict:
        source = json.loads(self.store.get(doc.key))
        actual = json_doc.content_hash(source)
        if source.get("content_sha256") != actual or (doc.content_sha256 and doc.content_sha256 != actual):
            raise Refused("hash_mismatch", f"{doc.key} has content hash {actual}, not the one asked for")
        if source.get("doc_id") != doc.doc_id or source.get("doc") != doc.kind:
            raise Refused("wrong_document", f"{doc.key} holds {source.get('doc_id')}, not {doc.doc_id}")
        return source

    def _approval(self, case_id: str, round_: int) -> dict:
        """Who approved and when, from the review service's record of the round's decision in the case store.
        publish.request names neither (a gap in the master's message)."""
        for key in self.store.list(f"case/{case_id}/reviews/"):
            record = json.loads(self.store.get(key))
            if record.get("event") == "review.decided" and record.get("round") == round_ and record.get("decision") == "approved":
                return {"approved_by_role": record["role"], "approved_at": record["decided_at"], "round": round_}
        raise Refused("not_approved", f"no approval of {case_id} round {round_} is recorded")

