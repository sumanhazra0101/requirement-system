"""The case archive (architecture-overview.md §4.9 steps 16-17; plan Task 11.1).

Written once, after approval or closing, and then read-only (the archive bucket is write-once). It copies what the case
store holds for each section of archive.write's `include`, and every published version of the documents with the
repository's record. A second archive.write for the case (a retry) is answered from the first and copies nothing.

The final outputs are the version the case ended with as the repository published it: the approved version of an
approved case (its own file and hash, §4.11), the closed version of a closed one; the manifest points at their copies.

The run records, the case record and the dispatches are the orchestrator's and the context layer's own records, which
no other component may read (layers meet only through messages). archive.write does not carry them yet; a section it
carries is written as it was sent, and one it doesn't is listed in the manifest as missing."""

from datetime import datetime, timezone

from psycopg.rows import dict_row
from pydantic_core import to_json

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.observability import tracing
from reqagent.publishing.repository import BUCKET, Repository
from reqagent.publishing.schemas import ARCHIVE_SECTIONS, ArchivedFile, ArchiveManifest

# Where each section lives in the case store, under case/<case_id>/.
FROM_CASE_STORE = {"all_rounds_outputs": ("outputs/",), "reviews": ("reviews/rev-", "reviews/hold-"), "revision_plans": ("reviews/rvp-",),
                   "task_results": ("results/",), "snapshots": ("snapshots/", "pages/")}
FROM_COMMAND = ("run_records", "case_record", "dispatches")  # the orchestrator's records, written as archive.write carries them
NOT_READABLE = "kept in another component's own records, which the archive may not read; not in archive.write either"
FINAL_STATUS = {"done": "approved", "closed": "closed_not_approved"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Archive:
    def __init__(self, pool, objects, *, clock=_now):
        self.pool, self.objects, self.clock = pool, objects, clock
        self.repository = Repository(pool)

    def write(self, cmd: m.ArchiveWrite) -> m.ArchiveWritten:
        key = ids.archive_key(cmd.case_id)
        with self.pool.connection() as conn:
            conn.execute("INSERT INTO app.archives (case_id, archive_key, final_status, written_at) VALUES (%s,%s,%s,%s) "
                         "ON CONFLICT (case_id) DO NOTHING", (cmd.case_id, key, cmd.final_status, self.clock()))
            row = conn.cursor(row_factory=dict_row).execute("SELECT * FROM app.archives WHERE case_id = %s", (cmd.case_id,)).fetchone()
        written = m.ArchiveWritten(event="archive.written", case_id=cmd.case_id, final_status=row["final_status"],
                                   archive_key=row["archive_key"], written_at=row["written_at"])
        if self.objects.meta(key + "manifest.json"):
            return written  # written once: this is a retry
        with tracing.span("archive.write", case_id=cmd.case_id, final_status=cmd.final_status) as span:
            files, missing = {}, {}
            for section in cmd.include:
                if section in FROM_CASE_STORE:
                    files[section] = [self._copy(src, key + src.removeprefix(f"case/{cmd.case_id}/"))
                                      for prefix in FROM_CASE_STORE[section] for src in self._known(f"case/{cmd.case_id}/{prefix}")]
                elif section in FROM_COMMAND and getattr(cmd, section, None) is not None:
                    target = f"{key}records/{section}.json"
                    data = to_json(getattr(cmd, section), indent=2, by_alias=True)
                    files[section] = [ArchivedFile(key=target, source=f"archive.write.{section}", sha256=self.objects.put(target, data))]
                elif section in ARCHIVE_SECTIONS:
                    missing[section] = NOT_READABLE
            documents = self.repository.records(cmd.case_id)
            files["published"] = [self._copy(src, key + "repository/" + src.removeprefix(f"{BUCKET}{cmd.case_id}/"))
                                  for d in documents for v in d.versions for src in self.repository.files(d.doc_id, v.version).values()]
            copies = {f.source: f.key for f in files["published"]}
            final = [self._final(o, documents, copies, FINAL_STATUS[written.final_status]) for o in cmd.final_outputs]
            manifest = ArchiveManifest(case_id=cmd.case_id, final_status=written.final_status, classification=cmd.classification,
                                       archive_key=key, written_at=written.written_at, final_outputs=final,
                                       documents=documents, files=files, missing=missing)
            self.objects.put(key + "manifest.json", manifest.model_dump_json(indent=2).encode())
            span.set(files=sum(len(f) for f in files.values()))
        return written

    def _final(self, out: m.Output, documents: list[m.DocumentRecord], copies: dict[str, str], status: str) -> m.Output:
        """The latest published version of the document with the case's final status, as copied into the archive;
        the output as named when none was published."""
        doc = next((d for d in documents if d.doc_id == ids.doc_id(out.kind, d.case_id)), None)
        version = next((v for v in reversed(doc.versions) if v.status == status), None) if doc else None
        if version is None:
            return out
        src = self.repository.files(doc.doc_id, version.version)
        return m.Output(kind=out.kind, key=copies[src["json"]], renditions={f: copies[k] for f, k in src.items() if f != "json"},
                        content_sha256=version.content_sha256)

    def _known(self, prefix: str) -> list[str]:
        """Keys under the prefix that the store's metadata knows (S3 may hold leftovers the store never wrote)."""
        return [k for k in self.objects.list(prefix) if self.objects.meta(k)]

    def _copy(self, source: str, target: str) -> ArchivedFile:
        return ArchivedFile(key=target, source=source, sha256=self.objects.put(target, self.objects.get(source)))
