"""Case memory (context-layer-spec.md §4, spec label L1): durable memory for the life of a case. The case record,
parts (with both search indexes), case brief, topics and their items, dispatches, tasks with their agent_task bodies,
open questions, result keys, review feedback and approved records. Attempts and sent_at stay with the orchestrator (D13)."""
from contextlib import contextmanager

from pgvector import Vector
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.context import schemas as s
from reqagent.core.messages import AgentTask
from reqagent.stores.indexes import CaseIndex

INDEX_VERSION = "1"


class CaseMemory:
    def __init__(self, pool, embedder):
        self.pool = pool
        self.embedder = embedder

    @contextmanager
    def _tx(self, conn=None):
        if conn is not None:
            yield conn
            return
        with self.pool.connection() as c, c.transaction():
            yield c

    def _rows(self, sql, args=()):
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, args).fetchall()

    # --- case record --------------------------------------------------------------------------
    def get_case(self, case_id: str) -> s.StoredCase | None:
        rows = self._rows("SELECT record FROM app.context_cases WHERE case_id = %s", (case_id,))
        return s.StoredCase.model_validate(rows[0]["record"]) if rows else None

    def put_case(self, case: s.StoredCase) -> None:
        with self._tx() as conn:
            conn.execute("""INSERT INTO app.context_cases (case_id, record) VALUES (%s, %s)
                            ON CONFLICT (case_id) DO UPDATE SET record = excluded.record, updated_at = now()""",
                         (case.case_id, Jsonb(case.model_dump(mode="json"))))

    # --- parts --------------------------------------------------------------------------------
    def put_parts(self, case_id: str, package_id: str | None, parts: list[s.StoredPart]) -> int:
        """Stores parts not already in the case (same part_id is skipped) and indexes them. Returns how many were new."""
        have = {r["part_id"] for r in self._rows("SELECT part_id FROM app.case_parts WHERE case_id = %s", (case_id,))}
        new = [p for p in parts if p.part_id not in have]
        searchable = [p for p in new if p.text and not p.quarantined]
        vectors = dict(zip([p.part_id for p in searchable], self.embedder.embed([p.text for p in searchable])))
        with self._tx() as conn:
            (seq,) = conn.execute("SELECT coalesce(max(seq), 0) FROM app.case_parts WHERE case_id = %s", (case_id,)).fetchone()
            for i, p in enumerate(new, start=seq + 1):
                vec = vectors.get(p.part_id)
                stored = p.model_copy(update={"package_id": package_id,
                                              "index": {"keyword": True, "vector": vec is not None, "index_version": INDEX_VERSION}})
                conn.execute("""INSERT INTO app.case_parts (case_id, part_id, package_id, source, seq, kind, text, model_policy,
                                quarantined, part, embedding, index_version) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                                ON CONFLICT DO NOTHING""",
                             (case_id, p.part_id, package_id, p.source, i, p.kind, p.text, p.model_policy, p.quarantined,
                              Jsonb(stored.model_dump(mode="json")), Vector(vec) if vec else None, INDEX_VERSION))
        return len(new)

    def get_parts(self, case_id: str, part_ids: list[str] | None = None) -> list[s.StoredPart]:
        rows = self._rows("SELECT part, model_policy FROM app.case_parts WHERE case_id = %s ORDER BY seq", (case_id,))
        parts = [s.StoredPart.model_validate(r["part"]).with_policy(r["model_policy"]) for r in rows]
        if part_ids is None:
            return parts
        by_id = {p.part_id: p for p in parts}
        return [by_id[i] for i in part_ids if i in by_id]

    def search(self, case_id: str, query: str, k: int) -> list[s.StoredPart]:
        """Best-matching parts by keyword, never quarantined ones."""
        hits = CaseIndex(self.pool, self.embedder).keyword(query, {"case_id": case_id}, k)
        return self.get_parts(case_id, [h["part_id"] for h in hits])

    # --- brief, topics, items -----------------------------------------------------------------
    def put_brief(self, brief: s.CaseBrief) -> None:
        with self._tx() as conn:
            conn.execute("""INSERT INTO app.case_brief (case_id, brief) VALUES (%s, %s)
                            ON CONFLICT (case_id) DO UPDATE SET brief = excluded.brief, updated_at = now()""",
                         (brief.case_id, Jsonb(brief.model_dump(mode="json"))))

    def get_brief(self, case_id: str) -> s.CaseBrief | None:
        rows = self._rows("SELECT brief FROM app.case_brief WHERE case_id = %s", (case_id,))
        return s.CaseBrief.model_validate(rows[0]["brief"]) if rows else None

    def put_topics(self, case_id: str, topics: list[s.Topic], items: list[s.PassOneItem]) -> None:
        with self._tx() as conn:
            for t in topics:
                conn.execute("""INSERT INTO app.case_topics (case_id, topic_id, topic) VALUES (%s,%s,%s)
                                ON CONFLICT (case_id, topic_id) DO UPDATE SET topic = excluded.topic, updated_at = now()""",
                             (case_id, t.topic_id, Jsonb(t.model_dump(mode="json"))))
            for i in items:
                conn.execute("""INSERT INTO app.case_items (case_id, item_id, item) VALUES (%s,%s,%s)
                                ON CONFLICT (case_id, item_id) DO UPDATE SET item = excluded.item""",
                             (case_id, i.item_id, Jsonb(i.model_dump(mode="json"))))

    def get_topics(self, case_id: str, topic_ids: list[str] | None = None) -> list[s.Topic]:
        rows = self._rows("SELECT topic FROM app.case_topics WHERE case_id = %s ORDER BY topic_id", (case_id,))
        topics = [s.Topic.model_validate(r["topic"]) for r in rows]
        return topics if topic_ids is None else [t for t in topics if t.topic_id in topic_ids]

    def get_items(self, case_id: str) -> list[s.PassOneItem]:
        return [s.PassOneItem.model_validate(r["item"])
                for r in self._rows("SELECT item FROM app.case_items WHERE case_id = %s ORDER BY item_id", (case_id,))]

    # --- dispatch, tasks, open questions -------------------------------------------------------
    def put_dispatch(self, case_id: str, run_id: str, record: s.DispatchRecord, bodies: list[AgentTask]) -> None:
        """The dispatch, every task with its agent_task body and every open question, in one transaction. Writing the
        same run's dispatch again (a resumed run) changes nothing."""
        lines = {t.task_id: t for t in record.tasks}
        with self._tx() as conn:
            conn.execute("""INSERT INTO app.case_dispatches (case_id, dispatch_id, run_id, dispatch) VALUES (%s,%s,%s,%s)
                            ON CONFLICT DO NOTHING""", (case_id, record.dispatch_id, run_id, Jsonb(record.model_dump(mode="json"))))
            for body in bodies:
                self.put_task(case_id, lines[body.task_id], body, conn=conn)
            self.put_open_questions(case_id, record.open_questions, conn=conn)

    def get_dispatch(self, case_id: str, run_id: str) -> s.DispatchRecord | None:
        rows = self._rows("SELECT dispatch FROM app.case_dispatches WHERE case_id = %s AND run_id = %s", (case_id, run_id))
        return s.DispatchRecord.model_validate(rows[0]["dispatch"]) if rows else None

    def dispatch_ids(self, case_id: str) -> list[str]:
        return [r["dispatch_id"] for r in self._rows("SELECT dispatch_id FROM app.case_dispatches WHERE case_id = %s ORDER BY dispatch_id", (case_id,))]

    def put_task(self, case_id: str, line: s.DispatchLine, body: AgentTask, conn=None) -> None:
        with self._tx(conn) as c:
            c.execute("""INSERT INTO app.case_tasks (case_id, task_id, dispatch_id, topic_id, need_id, need, agent,
                         evidence_part_ids, status, body) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                      (case_id, line.task_id, body.dispatch_id, line.topic_id, line.need_id, line.need, line.agent,
                       [e.part_id for e in body.evidence], line.status, Jsonb(body.model_dump(mode="json"))))

    def get_task(self, case_id: str, task_id: str) -> AgentTask:
        rows = self._rows("SELECT body FROM app.case_tasks WHERE case_id = %s AND task_id = %s", (case_id, task_id))
        if not rows:
            raise KeyError(f"no task {task_id} in case {case_id}")
        return AgentTask.model_validate(rows[0]["body"])

    def get_tasks(self, case_id: str) -> list[dict]:
        return self._rows("""SELECT task_id, dispatch_id, topic_id, need_id, need, agent, evidence_part_ids, status
                             FROM app.case_tasks WHERE case_id = %s ORDER BY task_id""", (case_id,))

    def put_open_questions(self, case_id: str, questions: list[s.OpenQuestion], conn=None) -> None:
        with self._tx(conn) as c:
            for q in questions:
                c.execute("INSERT INTO app.case_open_questions (case_id, question_id, question) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                          (case_id, q.question_id, Jsonb(q.model_dump(mode="json"))))

    def get_open_questions(self, case_id: str) -> list[s.OpenQuestion]:
        return [s.OpenQuestion.model_validate(r["question"]) for r in self._rows(
            "SELECT question FROM app.case_open_questions WHERE case_id = %s ORDER BY question_id", (case_id,))]

    # --- results, feedback, approval -------------------------------------------------------------
    def put_result_ref(self, case_id: str, task_id: str, result_key: str) -> None:
        with self._tx() as conn:
            conn.execute("""INSERT INTO app.case_results (case_id, task_id, result_key) VALUES (%s,%s,%s)
                            ON CONFLICT (case_id, task_id) DO UPDATE SET result_key = excluded.result_key""",
                         (case_id, task_id, result_key))

    def put_feedback(self, case_id: str, review_id: str, feedback: list[dict]) -> None:
        with self._tx() as conn:
            for f in feedback:
                conn.execute("""INSERT INTO app.case_feedback (case_id, feedback_id, review_id, feedback) VALUES (%s,%s,%s,%s)
                                ON CONFLICT DO NOTHING""", (case_id, f["feedback_id"], review_id, Jsonb(f)))

    def get_feedback(self, case_id: str, feedback_ids: list[str] | None = None) -> list[dict]:
        rows = [r["feedback"] for r in self._rows(
            "SELECT feedback FROM app.case_feedback WHERE case_id = %s ORDER BY feedback_id", (case_id,))]
        return rows if feedback_ids is None else [f for f in rows if f["feedback_id"] in feedback_ids]

    def write_approved(self, records: s.ApprovedRecords) -> None:
        with self._tx() as conn:
            conn.execute("""INSERT INTO app.case_approved (case_id, review_id, records) VALUES (%s,%s,%s)
                            ON CONFLICT (case_id, review_id) DO UPDATE SET records = excluded.records""",
                         (records.case_id, records.review_id, Jsonb(records.model_dump(mode="json"))))
