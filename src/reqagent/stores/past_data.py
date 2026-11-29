"""Past data (context-layer-spec.md §4, spec label L2): the approved results of earlier cases, written only when people
approve a case (context.update, plan GAP-008) and read by warm-up by exact keys. Each record is indexed for keyword and
vector search as it is stored; agents search it through the read-only PastDataIndex."""
from pgvector import Vector
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.context import schemas as s

KINDS = {"requirement": s.PastRequirement, "decision": s.PastDecision, "answer": s.PastAnswer, "term": s.PastTerm,
         "open_question": s.PastOpenQuestion}


class PastData:
    def __init__(self, pool, embedder):
        self.pool = pool
        self.embedder = embedder

    def _add(self, kind: str, record: s.PastRecord, text: str) -> None:
        (vec,) = self.embedder.embed([text])
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.past_records (record_id, kind, case_id, account_id, product_area, text, record, embedding)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (record_id) DO UPDATE SET text = excluded.text,
                            record = excluded.record, embedding = excluded.embedding""",
                         (record.record_id, kind, record.case_id, record.account_id, record.product_area, text,
                          Jsonb(record.model_dump(mode="json")), Vector(vec)))

    def add_requirement(self, r: s.PastRequirement) -> None:
        self._add("requirement", r, r.statement)

    def add_decision(self, d: s.PastDecision) -> None:
        self._add("decision", d, d.text)

    def add_answer(self, a: s.PastAnswer) -> None:
        self._add("answer", a, f"{a.question} {a.answer}")

    def add_term(self, t: s.PastTerm) -> None:
        self._add("term", t, f"{t.term}: {t.meaning or ''}")

    def add_open_question(self, q: s.PastOpenQuestion) -> None:
        self._add("open_question", q, q.question)

    def _records(self, where: str, args) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(
                f"SELECT kind, record FROM app.past_records WHERE {where} ORDER BY created_at DESC, record_id", args).fetchall()

    def get(self, record_id: str) -> s.PastRecord | None:
        rows = self._records("record_id = %s", (record_id,))
        return KINDS[rows[0]["kind"]].model_validate(rows[0]["record"]) if rows else None

    def lookup(self, q: s.PastDataQuery) -> s.PastDataResult:
        """Exact keys: the account or any of the participants, and the product area when the case has one. Most recent first."""
        if not q.account_id and not q.participant_ids:
            return s.PastDataResult()
        rows = self._records("(account_id = %s OR record->'participant_ids' ?| %s::text[]) AND (%s::text IS NULL OR product_area = %s)",
                             (q.account_id, q.participant_ids, q.product_area, q.product_area))
        by_kind = {k: [KINDS[k].model_validate(r["record"]) for r in rows if r["kind"] == k] for k in KINDS}
        records = [x for k in KINDS for x in by_kind[k]]
        cases = {p: len({r.case_id for r in records if p in r.participant_ids}) for p in q.participant_ids}
        return s.PastDataResult(previous_cases=list(dict.fromkeys(r["record"]["case_id"] for r in rows)),
                                approved_requirements=by_kind["requirement"], decisions=by_kind["decision"],
                                open_questions=[x.model_dump(mode="json") for x in by_kind["open_question"]],
                                known_terms=list(dict.fromkeys(t.term for t in by_kind["term"])),
                                participant_profiles=[{"participant_id": p, "past_cases": n} for p, n in cases.items() if n])
