"""The watched signals (architecture-overview.md §6.3; plan Task 4.1): stuck runs, deadline misses, failures by
reason code, quarantine and Brain-check drop rates, time waiting on people, and load. Read from the Postgres records
and events; counts, IDs and durations only. Alert thresholds come later (§6.3)."""
from datetime import UTC, datetime

from reqagent.observability.metrics import PEOPLE, steps
from reqagent.stores import records as rec

ACTIVE_RUNS = ("context_running", "agents_running")


def _when(v) -> datetime | None:
    return datetime.fromisoformat(v) if isinstance(v, str) else v


class Signals:
    def __init__(self, pool, now: datetime | None = None):
        self.pool, self.now = pool, now or datetime.now(UTC)
        self._steps = None

    def _rows(self, sql: str, args=()) -> list[tuple]:
        with self.pool.connection() as conn:
            return conn.execute(sql, args).fetchall()

    def steps(self) -> list[dict]:
        """Every case's steps (metrics.steps), each with its case_id."""
        if self._steps is None:
            self._steps = [s | {"case_id": c} for (c,) in self._rows("SELECT case_id FROM app.cases ORDER BY case_id")
                           for s in steps(rec.events_since(self.pool, c, 0))]
        return self._steps

    def _late(self) -> list[dict]:
        return [s for s in self.steps() if s["ended_at"] is None and s["deadline"] and _when(s["deadline"]) < self.now]

    def stuck_runs(self) -> list[dict]:
        """Running runs with no event since a step's deadline passed."""
        active = {r for (r,) in self._rows("SELECT run_id FROM app.runs WHERE state = ANY(%s)", (list(ACTIVE_RUNS),))}
        last = {}
        for s in self.steps():
            last[s["run_id"]] = max(t for t in (last.get(s["run_id"]), s["started_at"], s["ended_at"]) if t)
        return [{"case_id": s["case_id"], "run_id": s["run_id"], "step": s["step"], "task_id": s["task_id"],
                 "deadline": s["deadline"]}
                for s in self._late() if s["run_id"] in active and last[s["run_id"]] < _when(s["deadline"])]

    def deadline_misses(self) -> dict:
        """Recorded deadline_missed failures by step, and commands still unanswered past their deadline."""
        failed = dict(self._rows("SELECT step, count(*) FROM app.failures WHERE reason_code = 'deadline_missed' GROUP BY step"))
        return {"failed": failed, "open": [{k: s[k] for k in ("case_id", "run_id", "step", "task_id", "deadline")}
                                           for s in self._late()]}

    def failures_by_reason(self) -> dict[str, int]:
        return dict(self._rows("SELECT reason_code, count(*) FROM app.failures GROUP BY reason_code ORDER BY reason_code"))

    def quarantine_rate(self) -> float | None:
        """Quarantined files over all files, from the package manifests' counts."""
        (q, total), = self._rows("""SELECT sum((c->>'quarantined')::int), sum((c->>'accepted')::int + (c->>'quarantined')::int
                                           + (c->>'rejected')::int)
                                    FROM (SELECT output->'manifest'->'counts' AS c FROM app.step_io
                                          WHERE component = 'ingestion.package_store') x WHERE c IS NOT NULL""")
        return q / total if total else None

    def check_drop_rate(self) -> float | None:
        """Items the code checks dropped over all items the Brain found (first pass, context.extract_items)."""
        (dropped, kept), = self._rows("""SELECT sum(jsonb_array_length(checks->'dropped')), sum(jsonb_array_length(output))
                                         FROM app.step_io WHERE component = 'context.extract_items'
                                         AND jsonb_typeof(checks->'dropped') = 'array' AND jsonb_typeof(output) = 'array'""")
        return dropped / (dropped + kept) if dropped is not None and dropped + kept else None

    def waiting_on_people(self) -> dict:
        """Open review requests with their age, and the time already spent waiting on decided ones."""
        people = [s for s in self.steps() if s["step"] in PEOPLE]
        return {"open": [{"case_id": s["case_id"], "run_id": s["run_id"], "step": s["step"],
                          "waited_s": (self.now - s["started_at"]).total_seconds()} for s in people if s["ended_at"] is None],
                "decided_s": sum(s["waiting_s"] for s in people if s["ended_at"] is not None)}

    def load(self) -> dict:
        (runs,), = self._rows("SELECT count(*) FROM app.runs WHERE state = ANY(%s)", (list(ACTIVE_RUNS),))
        tasks = dict(self._rows("SELECT state, count(*) FROM app.tasks GROUP BY state"))
        return {"runs_in_flight": runs, "tasks_in_flight": tasks.get("sent", 0),
                "tasks_queued": tasks.get("ready", 0) + tasks.get("waiting", 0)}

    def all(self) -> dict:
        return {name: getattr(self, name)() for name in ("stuck_runs", "deadline_misses", "failures_by_reason",
                                                         "quarantine_rate", "check_drop_rate", "waiting_on_people", "load")}
