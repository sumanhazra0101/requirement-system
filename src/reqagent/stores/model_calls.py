"""Model calls (plan Task 4.4; OB.4): one row per call the model gateway answers, live or replayed, with its tokens.
Metrics read tokens and cost from here; the gateway counts a case's live calls here for its per-case budget."""
from psycopg.rows import dict_row


class ModelCalls:
    def __init__(self, pool):
        self.pool = pool

    def add(self, *, case_id, run_id, step, model, tokens_in, tokens_out, replayed, started_at, ended_at,
            outcome: str = "answered", detail: str | None = None) -> None:
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.model_calls (case_id, run_id, step, model, provider, tokens_in, tokens_out, replayed,
                            started_at, ended_at, outcome, detail) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                         (case_id, run_id, step, model, model.split("/", 1)[0] if model else None, tokens_in, tokens_out, replayed,
                          started_at, ended_at, "replayed" if replayed else outcome, detail))

    def summary(self) -> list[dict]:
        """Model evals from real runs: per step and model, the calls and how each ended, with average tokens and time."""
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute("""
                SELECT step, model, count(*)::int AS calls,
                       (count(*) FILTER (WHERE outcome = 'answered'))::int AS answered,
                       (count(*) FILTER (WHERE outcome = 'failed'))::int AS failed,
                       (count(*) FILTER (WHERE outcome = 'refused'))::int AS refused,
                       (count(*) FILTER (WHERE outcome = 'replayed'))::int AS replayed,
                       round((count(*) FILTER (WHERE outcome = 'answered'))::numeric / count(*), 4)::float AS answered_share,
                       round(avg(tokens_in) FILTER (WHERE outcome = 'answered'))::int AS tokens_in_avg,
                       round(avg(tokens_out) FILTER (WHERE outcome = 'answered'))::int AS tokens_out_avg,
                       round(avg(extract(epoch FROM ended_at - started_at))::numeric, 2)::float AS seconds_avg
                FROM app.model_calls GROUP BY step, model ORDER BY step, model NULLS LAST""").fetchall()

    def live_calls(self, case_id: str) -> int:
        with self.pool.connection() as conn:
            return conn.execute("SELECT count(*) FROM app.model_calls WHERE case_id = %s AND NOT replayed", (case_id,)).fetchone()[0]

    def for_case(self, case_id: str) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(
                "SELECT * FROM app.model_calls WHERE case_id = %s ORDER BY call_id", (case_id,)).fetchall()
