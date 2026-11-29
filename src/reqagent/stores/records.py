"""The orchestrator's records, the event log and step records. IDs and statuses only, except step records,
which hold each component's input and output for the UI and never leave this database."""
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.core.enums import ALLOWED_CASE, ALLOWED_RUN, CaseState, ReasonCode, RunState, TaskState
from reqagent.stores.db import connect, transaction


class IllegalTransition(ValueError):
    pass


def _one(pool, sql, args=()):
    with pool.connection() as conn:
        return conn.cursor(row_factory=dict_row).execute(sql, args).fetchone()


def _all(pool, sql, args=()):
    with pool.connection() as conn:
        return conn.cursor(row_factory=dict_row).execute(sql, args).fetchall()


def _move(pool, table, key, id_, new, allowed):
    """Move to a new state if the master's tables allow it. Moving to the state it is already in is a no-op,
    so a step that runs again after a crash is safe."""
    with transaction(pool) as conn:
        row = conn.execute(f"SELECT state FROM app.{table} WHERE {key} = %s FOR UPDATE", (id_,)).fetchone()
        old = type(new)(row[0])
        if old == new:
            return
        if new not in allowed[old]:
            raise IllegalTransition(f"{table} {id_}: {old} -> {new}")
        conn.execute(f"UPDATE app.{table} SET state = %s, updated_at = now() WHERE {key} = %s", (new, id_))
        conn.execute("INSERT INTO app.transitions (entity, entity_id, from_state, to_state) VALUES (%s,%s,%s,%s)",
                     (table[:-1], id_, old, new))


# --- cases and runs ----------------------------------------------------------
def create_case(pool, case_id: str, trace_id: str) -> None:
    with transaction(pool) as conn:
        conn.execute("INSERT INTO app.cases (case_id, trace_id, state) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                     (case_id, trace_id, CaseState.collecting))
        conn.execute("""INSERT INTO app.transitions (entity, entity_id, from_state, to_state)
                        SELECT 'case', %s, NULL, %s WHERE NOT EXISTS
                        (SELECT 1 FROM app.transitions WHERE entity = 'case' AND entity_id = %s)""",
                     (case_id, CaseState.collecting, case_id))


def get_case(pool, case_id: str) -> dict | None:
    return _one(pool, "SELECT * FROM app.cases WHERE case_id = %s", (case_id,))


def set_case_state(pool, case_id: str, new: CaseState) -> None:
    _move(pool, "cases", "case_id", case_id, new, ALLOWED_CASE)


def add_run(pool, run_id, case_id, *, round_: int, started_by: str, package_id=None, state=RunState.context_running) -> None:
    with transaction(pool) as conn:
        added = conn.execute("""INSERT INTO app.runs (run_id, case_id, round, started_by, package_id, state)
                                VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING run_id""",
                             (run_id, case_id, round_, started_by, package_id, state)).fetchone()
        if added:
            conn.execute("INSERT INTO app.transitions (entity, entity_id, from_state, to_state) VALUES ('run', %s, NULL, %s)",
                         (run_id, state))


def runs_for_case(pool, case_id: str) -> list[dict]:
    return _all(pool, "SELECT * FROM app.runs WHERE case_id = %s ORDER BY created_at, run_id", (case_id,))


def transitions(pool, entity_id: str) -> list[tuple[str | None, str]]:
    rows = _all(pool, "SELECT from_state, to_state FROM app.transitions WHERE entity_id = %s ORDER BY transition_id", (entity_id,))
    return [(r["from_state"], r["to_state"]) for r in rows]


def get_run(pool, run_id: str) -> dict | None:
    return _one(pool, "SELECT * FROM app.runs WHERE run_id = %s", (run_id,))


def set_run_state(pool, run_id: str, new: RunState) -> None:
    _move(pool, "runs", "run_id", run_id, new, ALLOWED_RUN)


# --- tasks and failures --------------------------------------------------------
def upsert_task(pool, task_id, run_id, case_id, *, agent, depends_on, state, related_to=None, rerun_of=None) -> None:
    with pool.connection() as conn:
        conn.execute(
            """INSERT INTO app.tasks (task_id, run_id, case_id, agent, depends_on, state, related_to, rerun_of)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (task_id) DO NOTHING""",
            (task_id, run_id, case_id, agent, depends_on, state, related_to, rerun_of))


def get_task(pool, task_id: str) -> dict | None:
    return _one(pool, "SELECT * FROM app.tasks WHERE task_id = %s", (task_id,))


def set_task_state(pool, task_id: str, state: TaskState, result_key: str | None = None, reason: str | None = None) -> None:
    with pool.connection() as conn:
        conn.execute("""UPDATE app.tasks SET state = %s, result_key = coalesce(%s, result_key), reason_code = %s, updated_at = now()
                        WHERE task_id = %s""", (state, result_key, reason, task_id))


def tasks_for_case(pool, case_id: str) -> list[dict]:
    return _all(pool, "SELECT task_id, run_id, agent, depends_on, state, attempts, result_key, reason_code FROM app.tasks "
                      "WHERE case_id = %s ORDER BY task_id", (case_id,))


def record_attempt(pool, task_id: str, attempt: int) -> None:
    """The orchestrator owns attempts and sent_at (D13). It records the attempt number the command carries,
    so writing it again (a step re-run after a crash) changes nothing."""
    with pool.connection() as conn:
        conn.execute("""UPDATE app.tasks SET attempts = GREATEST(attempts, %s), sent_at = coalesce(sent_at, now()), state = %s,
                        updated_at = now() WHERE task_id = %s""", (attempt, TaskState.sent, task_id))


def record_failure(pool, case_id, run_id, task_id, *, step: str, reason: ReasonCode, detail: str, checkpoint: dict | None,
                   key: str | None = None) -> None:
    """With a key, the same failure is recorded once even if the step reporting it runs again."""
    cp = checkpoint or {}
    with transaction(pool) as conn:
        conn.execute(
            """INSERT INTO app.failures (case_id, run_id, task_id, step, reason_code, detail, checkpoint_key, after_step, next_step, failure_key)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (failure_key) DO NOTHING""",
            (case_id, run_id, task_id, step, reason, detail, cp.get("key"), cp.get("after_step"), cp.get("next_step"), key))
        if task_id:
            conn.execute("UPDATE app.tasks SET state = %s, reason_code = %s, updated_at = now() WHERE task_id = %s",
                         (TaskState.failed, reason, task_id))


def get_failure(pool, key: str) -> dict | None:
    return _one(pool, "SELECT * FROM app.failures WHERE failure_key = %s", (key,))


def failures(pool, case_id: str) -> list[dict]:
    return _all(pool, "SELECT * FROM app.failures WHERE case_id = %s ORDER BY failure_id", (case_id,))


# --- event log -------------------------------------------------------------------
def append_event(pool, case_id: str, message_id: str, type_: str, envelope: dict, *, idem_key: str | None = None) -> int | None:
    """Returns the event's sequence number, or None when an event with the same key was already recorded.
    The key defaults to the message_id."""
    row = _one(pool, """INSERT INTO app.events (message_id, idem_key, case_id, type, envelope) VALUES (%s,%s,%s,%s,%s)
                        ON CONFLICT (idem_key) DO NOTHING RETURNING seq""",
               (message_id, idem_key or message_id, case_id, type_, Jsonb(envelope)))
    return row["seq"] if row else None


def get_event(pool, idem_key: str) -> dict | None:
    return _one(pool, "SELECT * FROM app.events WHERE idem_key = %s", (idem_key,))


def events_since(pool, case_id: str, after_seq: int) -> list[dict]:
    return _all(pool, "SELECT * FROM app.events WHERE case_id = %s AND seq > %s ORDER BY seq", (case_id, after_seq))


def listen_events(url: str, *, ready=None, limit: int | None = None):
    """Yield (case_id, seq) for each new event, as Postgres notifies them."""
    with connect(url) as conn:
        conn.autocommit = True
        conn.execute("LISTEN case_events")
        if ready:
            ready.set()
        for n, note in enumerate(conn.notifies()):
            case_id, seq = note.payload.rsplit(":", 1)
            yield case_id, int(seq)
            if limit and n + 1 >= limit:
                return


# --- step records ----------------------------------------------------------------
def record_step(pool, case_id, run_id, round_, component, *, input_, output, checks=None, reasoning=None,
                status: str, span_id: str | None = None) -> int:
    row = _one(pool, """INSERT INTO app.step_io (case_id, run_id, round, component, span_id, input, output, checks, reasoning, status, ended_at)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now()) RETURNING step_io_id""",
               (case_id, run_id, round_, component, span_id, Jsonb(input_), Jsonb(output),
                Jsonb(checks) if checks is not None else None, Jsonb(reasoning) if reasoning is not None else None, status))
    return row["step_io_id"]


def get_step(pool, step_io_id: int) -> dict | None:
    return _one(pool, "SELECT * FROM app.step_io WHERE step_io_id = %s", (step_io_id,))


def steps_for_case(pool, case_id: str, component: str | None = None) -> list[dict]:
    if component:
        return _all(pool, "SELECT * FROM app.step_io WHERE case_id = %s AND component = %s ORDER BY step_io_id", (case_id, component))
    return _all(pool, "SELECT * FROM app.step_io WHERE case_id = %s ORDER BY step_io_id", (case_id,))
