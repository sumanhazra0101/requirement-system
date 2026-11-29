"""Working memory (context-layer-spec.md §4, spec label L0): the Brain's scratch space for one run. The window plan,
each finished window's checked items (a row per window is the checkpoint a resumed run starts from) and the stage. Failed
windows are counted from the layer's failed extract step records.
Cleared at the end of the run."""
from datetime import datetime, timezone

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.context import schemas as s


class WorkingMemory:
    def __init__(self, pool):
        self.pool = pool

    def _rows(self, sql, args=()):
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, args).fetchall()

    def put_window_plan(self, run_id: str, plan: s.WindowPlan) -> None:
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.working_windows (run_id, case_id, plan) VALUES (%s,%s,%s)
                            ON CONFLICT (run_id) DO UPDATE SET plan = excluded.plan""",
                         (run_id, plan.case_id, Jsonb(plan.model_dump(mode="json"))))

    def get_window_plan(self, run_id: str) -> s.WindowPlan | None:
        rows = self._rows("SELECT plan FROM app.working_windows WHERE run_id = %s", (run_id,))
        return s.WindowPlan.model_validate(rows[0]["plan"]) if rows else None

    def put_items(self, run_id: str, window_id: str, items: list[s.PassOneItem], dropped: int) -> None:
        """A window's checked items; the window counts as done."""
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.working_items (run_id, window_id, items, dropped) VALUES (%s,%s,%s,%s)
                            ON CONFLICT (run_id, window_id) DO UPDATE SET items = excluded.items, dropped = excluded.dropped""",
                         (run_id, window_id, Jsonb([i.model_dump(mode="json") for i in items]), dropped))

    def done_windows(self, run_id: str) -> set[str]:
        return {r["window_id"] for r in self._rows("SELECT window_id FROM app.working_items WHERE run_id = %s", (run_id,))}

    def get_items(self, run_id: str) -> list[s.PassOneItem]:
        rows = self._rows("SELECT items FROM app.working_items WHERE run_id = %s ORDER BY window_id", (run_id,))
        return [s.PassOneItem.model_validate(i) for r in rows for i in r["items"]]

    def set_progress(self, run_id: str, case_id: str, stage: s.Stage) -> None:
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.working_progress (run_id, case_id, stage) VALUES (%s,%s,%s)
                            ON CONFLICT (run_id) DO UPDATE SET stage = excluded.stage, checkpoint_at = now()""",
                         (run_id, case_id, stage))

    def get_progress(self, run_id: str) -> s.WorkingProgress | None:
        rows = self._rows("SELECT case_id, stage, checkpoint_at FROM app.working_progress WHERE run_id = %s", (run_id,))
        if not rows:
            return None
        plan = self.get_window_plan(run_id)
        done = self._rows("SELECT window_id, jsonb_array_length(items) AS n, dropped FROM app.working_items WHERE run_id = %s", (run_id,))
        # a window failed when its extract step record failed and no later attempt finished it
        failed = self._rows("""SELECT DISTINCT input->'window'->>'window_id' AS w FROM app.step_io WHERE run_id = %s AND status = 'failed'
                               AND component = 'context.extract_items'""", (run_id,))
        return s.WorkingProgress(case_id=rows[0]["case_id"], stage=rows[0]["stage"],
                                 windows={"total": len(plan.windows) if plan else 0, "done": len(done), "failed": len({r["w"] for r in failed} - {r["window_id"] for r in done})},
                                 items={"count": sum(r["n"] for r in done), "dropped_by_checks": sum(r["dropped"] for r in done)},
                                 checkpoint_at=rows[0]["checkpoint_at"] or datetime.now(timezone.utc))

    def clear(self, run_id: str) -> None:
        with self.pool.connection() as conn, conn.transaction():
            for table in ("working_items", "working_windows", "working_progress"):
                conn.execute(f"DELETE FROM app.{table} WHERE run_id = %s", (run_id,))
