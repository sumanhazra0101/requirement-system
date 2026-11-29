"""Knowledge store and index (plan Task K.6). Documents and chunks in Postgres: a chunk has its exact text, its
locator, a full-text entry (GIN) and a vector (HNSW). `replace` swaps a document's chunks in one transaction, so a
search sees the old version or the new one, never a mix. KnowledgeIndex is the keyword and vector retriever the
retrieval pipeline calls for knowledge.search, with the same interface as stores.indexes."""
import re

from pgvector import Vector
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.knowledge.embed import text_sha
from reqagent.knowledge.schemas import Chunk, IndexedDocument, IndexJob, IndexReport, SourceDocument
from reqagent.stores.db import transaction

COLUMNS = "c.chunk_id, c.doc_id, c.collection, c.text, c.locator, d.title, d.metadata"
FROM = "app.knowledge_chunks c JOIN app.knowledge_documents d USING (doc_id)"
KEYWORD_SQL = f"""SELECT {COLUMNS}, ts_rank_cd(c.tsv, q) AS score FROM {FROM}, websearch_to_tsquery('english', %s) q
                  WHERE c.tsv @@ q AND c.collection = %s ORDER BY score DESC, c.chunk_id LIMIT %s"""
VECTOR_SQL = f"""SELECT {COLUMNS}, 1 - (c.embedding <=> %s) AS score FROM {FROM}
                 WHERE c.collection = %s AND c.embedding_model = %s ORDER BY c.embedding <=> %s LIMIT %s"""
SOURCE_TAG = re.compile(r"\[(S\d+)\]")


class KnowledgeStore:
    def __init__(self, pool):
        self.pool = pool

    def known(self, collection: str) -> dict[str, tuple[str, int]]:
        """doc_id -> (sha256, version) of what is indexed in the collection."""
        with self.pool.connection() as conn:
            rows = conn.execute("SELECT doc_id, sha256, version FROM app.knowledge_documents WHERE collection = %s", (collection,))
            return {d: (s, v) for d, s, v in rows}

    def stored_by(self, job_id: str) -> dict[str, int]:
        """sha256 -> chunk count of each file this job has stored."""
        with self.pool.connection() as conn:
            return dict(conn.execute("""SELECT d.sha256, count(c.chunk_id) FROM app.knowledge_documents d
                                        LEFT JOIN app.knowledge_chunks c USING (doc_id) WHERE d.job_id = %s GROUP BY 1""", (job_id,)))

    def cached(self, model: str, shas: list[str]) -> dict[str, list[float]]:
        """Vectors already made by this model for these texts: the embedding cache."""
        with self.pool.connection() as conn:
            rows = conn.execute("""SELECT DISTINCT ON (text_sha256) text_sha256, embedding FROM app.knowledge_chunks
                                   WHERE embedding_model = %s AND text_sha256 = ANY(%s)""", (model, shas))
            return {h: [float(x) for x in v.to_list()] for h, v in rows}

    def replace(self, doc: SourceDocument, chunks: list[Chunk], vectors: list[list[float]], *, model: str, job_id: str) -> None:
        """The document's new version and its chunks, replacing the old ones, in one transaction."""
        with transaction(self.pool) as conn:
            conn.execute("""INSERT INTO app.knowledge_documents (doc_id, collection, source_uri, sha256, version, title, metadata, job_id)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (doc_id) DO UPDATE SET collection = excluded.collection,
                            source_uri = excluded.source_uri, sha256 = excluded.sha256, version = excluded.version,
                            title = excluded.title, metadata = excluded.metadata, job_id = excluded.job_id, indexed_at = now()""",
                         (doc.doc_id, doc.collection, doc.source_uri, doc.sha256, doc.version, doc.title, Jsonb(doc.metadata), job_id))
            conn.execute("DELETE FROM app.knowledge_chunks WHERE doc_id = %s", (doc.doc_id,))
            conn.cursor().executemany(
                """INSERT INTO app.knowledge_chunks (chunk_id, doc_id, collection, seq, text, locator, token_count, text_sha256,
                   embedding_model, embedding) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                [(c.chunk_id, doc.doc_id, doc.collection, n, c.text, Jsonb(c.locator.model_dump(mode="json")), c.token_count,
                  text_sha(c.text), model, Vector(v)) for n, (c, v) in enumerate(zip(chunks, vectors, strict=True), 1)])

    def delete(self, doc_id: str) -> bool:
        with self.pool.connection() as conn:
            return conn.execute("DELETE FROM app.knowledge_documents WHERE doc_id = %s", (doc_id,)).rowcount > 0

    def report(self) -> list[IndexReport]:
        with self.pool.connection() as conn:
            rows = conn.execute("""SELECT d.collection, d.doc_id, d.title, d.version, count(c.chunk_id)
                                   FROM app.knowledge_documents d LEFT JOIN app.knowledge_chunks c USING (doc_id)
                                   GROUP BY 1, 2, 3, 4 ORDER BY 1, 2""").fetchall()
        out: dict[str, list[IndexedDocument]] = {}
        for col, doc_id, title, version, n in rows:
            out.setdefault(col, []).append(IndexedDocument(doc_id=doc_id, title=title, version=version, chunks=n))
        return [IndexReport(collection=c, documents=d) for c, d in out.items()]

    # --- index jobs ---------------------------------------------------------------------------------------
    def save_job(self, job: IndexJob, folder: str) -> None:
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.knowledge_jobs (job_id, collection, folder, status, job) VALUES (%s,%s,%s,%s,%s)
                            ON CONFLICT (job_id) DO UPDATE SET status = excluded.status, job = excluded.job, updated_at = now()""",
                         (job.job_id, job.collection, folder, job.status, Jsonb(job.model_dump(mode="json"))))

    def running_job(self, collection: str, folder: str) -> IndexJob | None:
        """A job for this folder that never finished (its process stopped), to resume."""
        with self.pool.connection() as conn:
            row = conn.execute("""SELECT job FROM app.knowledge_jobs WHERE collection = %s AND folder = %s AND status = 'running'
                                  ORDER BY started_at DESC LIMIT 1""", (collection, folder)).fetchone()
        return IndexJob.model_validate(row[0]) if row else None


class KnowledgeIndex:
    """The keyword and vector retrievers over one collection's chunks. Each row carries the chunk's locator, its
    document's title and as_of, and the document sources the chunk cites ([S1] tags), so a hit can be cited."""
    FILTERS = {"collection"}

    def __init__(self, pool, embedder, collections: dict):
        self.pool, self.embedder, self.collections = pool, embedder, collections

    def _collection(self, filters: dict) -> str:
        if unknown := set(filters) - self.FILTERS:
            raise ValueError(f"unknown filters {sorted(unknown)}")
        if "collection" not in filters:
            raise ValueError("a knowledge search is always scoped to one collection")
        return filters["collection"]

    @staticmethod
    def _row(r: dict) -> dict:
        meta = r.pop("metadata")
        cited = set(SOURCE_TAG.findall(r["text"]))
        return r | {"as_of": meta.get("as_of"), "classification": meta.get("classification", "public"),
                    "sources": [s for s in meta.get("sources", []) if s.get("id") in cited], "score": float(r["score"])}

    def keyword(self, query: str, filters: dict, k: int) -> list[dict]:
        with self.pool.connection() as conn:
            rows = conn.cursor(row_factory=dict_row).execute(KEYWORD_SQL, [query, self._collection(filters), k]).fetchall()
        return [self._row(r) for r in rows]

    def vector(self, query: str, filters: dict, k: int) -> list[dict]:
        collection = self._collection(filters)
        vec = Vector(self.embedder.embed([query])[0])
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")  # a filtered search still returns k rows
            rows = conn.cursor(row_factory=dict_row).execute(VECTOR_SQL, [vec, collection, self.embedder.model, vec, k]).fetchall()
        return sorted((self._row(r) for r in rows), key=lambda r: -r["score"])  # relaxed order: re-sort the k rows found
