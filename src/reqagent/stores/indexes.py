"""The two search indexes (plan Task 3.5; technology selection §5), both read-only:
- keyword: Postgres full-text search on a generated tsvector column (GIN), `websearch_to_tsquery`, ranked by `ts_rank_cd`;
- vector: pgvector cosine distance on an HNSW index, with `hnsw.iterative_scan` so a filtered search still returns k rows.
The case index covers case memory's parts, never quarantined ones; the past data index covers past data. Records are
indexed when case memory or past data stores them."""
from pgvector import Vector
from psycopg.rows import dict_row


class _Index:
    TABLE = COLUMNS = ID = ""
    BASE = "true"
    FILTERS: set[str] = set()

    def __init__(self, pool, embedder):
        self.pool = pool
        self.embedder = embedder

    def _where(self, filters: dict) -> tuple[str, list]:
        if unknown := set(filters) - self.FILTERS:
            raise ValueError(f"unknown filters {sorted(unknown)}")
        return " AND ".join([self.BASE] + [f"{k} = %s" for k in filters]), list(filters.values())

    def keyword(self, query: str, filters: dict, k: int) -> list[dict]:
        where, args = self._where(filters)
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(
                f"""SELECT {self.COLUMNS}, ts_rank_cd(tsv, q) AS score FROM {self.TABLE}, websearch_to_tsquery('english', %s) q
                    WHERE tsv @@ q AND {where} ORDER BY score DESC, {self.ID} LIMIT %s""", [query, *args, k]).fetchall()

    def vector(self, query: str, filters: dict, k: int) -> list[dict]:
        where, args = self._where(filters)
        vec = Vector(self.embedder.embed([query])[0])
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")
            rows = conn.cursor(row_factory=dict_row).execute(
                f"""SELECT {self.COLUMNS}, 1 - (embedding <=> %s) AS score FROM {self.TABLE}
                    WHERE embedding IS NOT NULL AND {where} ORDER BY embedding <=> %s LIMIT %s""", [vec, *args, vec, k]).fetchall()
        return sorted(rows, key=lambda r: -r["score"])  # relaxed order: re-sort the k rows found


class CaseIndex(_Index):
    TABLE, ID = "app.case_parts", "part_id"
    COLUMNS = "case_id, part_id, source, kind, text, model_policy"
    BASE = "NOT quarantined"
    FILTERS = {"case_id", "source", "kind"}

    def _where(self, filters):
        if "case_id" not in filters:
            raise ValueError("a case search is always scoped to one case")
        return super()._where(filters)


class PastDataIndex(_Index):
    TABLE, ID = "app.past_records", "record_id"
    COLUMNS = "record_id, kind, case_id, account_id, product_area, text"
    FILTERS = {"account_id", "product_area", "kind", "case_id"}
