"""The document repository (architecture-overview.md §4.11): every version of each BRD and ERD, with its status and its
JSON, Markdown and PDF. A version is written once and never changed; a newer version marks the older ones superseded.
`current` is the approved version if there is one, otherwise the latest."""
import json

from psycopg.rows import dict_row

from reqagent.core import messages as m

BUCKET = "s3://reqagent-repository/"


class VersionTaken(Exception):
    """The version is already published with other content; it is never overwritten."""


def url(case_id: str, kind: str, version: int) -> str:
    return f"docrepo://{case_id}/{kind}/v{version}"


def file_key(case_id: str, kind: str, version: int, name: str) -> str:
    return f"{BUCKET}{case_id}/{kind}/v{version}/{name}"


class Repository:
    def __init__(self, pool):
        self.pool = pool

    def _rows(self, doc_id: str) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(
                "SELECT * FROM app.repo_versions WHERE doc_id = %s ORDER BY version", (doc_id,)).fetchall()

    def version(self, doc_id: str, version: int) -> m.DocumentVersion | None:
        row = next((r for r in self._rows(doc_id) if r["version"] == version), None)
        return _entry(row) if row else None

    def files(self, doc_id: str, version: int) -> dict[str, str]:
        return next(r["files"] for r in self._rows(doc_id) if r["version"] == version)

    def find(self, doc_id: str, status: str, content_sha256: str) -> m.DocumentVersion | None:
        """A version already published with this status and content (a retry of a closed version's publish)."""
        row = next((r for r in self._rows(doc_id) if (r["was"] or r["status"]) == status and r["content_sha256"] == content_sha256), None)
        return _entry(row) if row else None

    def next_version(self, doc_id: str) -> int:
        return max((r["version"] for r in self._rows(doc_id)), default=0) + 1

    def record(self, doc_id: str) -> m.DocumentRecord | None:
        with self.pool.connection() as conn:
            doc = conn.cursor(row_factory=dict_row).execute("SELECT * FROM app.repo_documents WHERE doc_id = %s", (doc_id,)).fetchone()
        if doc is None:
            return None
        rows = self._rows(doc_id)
        approved = [r["version"] for r in rows if r["status"] == "approved"]
        return m.DocumentRecord(doc_id=doc_id, case_id=doc["case_id"], title=doc["title"],
                                current=max(approved) if approved else rows[-1]["version"],
                                versions=[_entry(r) for r in rows], renditions=["json", "md", "pdf"])

    def records(self, case_id: str) -> list[m.DocumentRecord]:
        with self.pool.connection() as conn:
            doc_ids = [r[0] for r in conn.execute("SELECT doc_id FROM app.repo_documents WHERE case_id = %s ORDER BY doc_id", (case_id,))]
        return [self.record(d) for d in doc_ids]

    def add(self, *, doc_id: str, case_id: str, kind: str, title: str, classification: str, entry: m.DocumentVersion,
            files: dict[str, str], published_by: str) -> m.DocumentVersion:
        """Record a version whose files are already stored. The same content again is a retry and returns the stored
        version; other content under a taken version number raises VersionTaken."""
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("INSERT INTO app.repo_documents (doc_id, case_id, kind, title, classification) VALUES (%s,%s,%s,%s,%s) "
                         "ON CONFLICT (doc_id) DO NOTHING", (doc_id, case_id, kind, title, classification))
            inserted = conn.execute(
                """INSERT INTO app.repo_versions (doc_id, version, round, status, approved_by_role, approved_at, published_at,
                                                  content_sha256, url, files, published_by)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (doc_id, version) DO NOTHING RETURNING version""",
                (doc_id, entry.version, entry.round, entry.status, entry.approved_by_role, entry.approved_at, entry.published_at,
                 entry.content_sha256, entry.url, json.dumps(files), published_by)).fetchone()
            if inserted:
                conn.execute("UPDATE app.repo_versions SET was = status, status = 'superseded' "
                             "WHERE doc_id = %s AND version < %s AND status <> 'superseded'", (doc_id, entry.version))
        stored = self.version(doc_id, entry.version)
        if stored.content_sha256 != entry.content_sha256:
            raise VersionTaken(f"{doc_id} v{entry.version} is already published with other content")
        return stored


def _entry(row: dict) -> m.DocumentVersion:
    return m.DocumentVersion(version=row["version"], round=row["round"], status=row["status"], was=row["was"],
                             approved_by_role=row["approved_by_role"], approved_at=row["approved_at"],
                             published_at=row["published_at"], content_sha256=row["content_sha256"], url=row["url"])
