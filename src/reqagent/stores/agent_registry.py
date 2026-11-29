"""Agent registry: every definition version, its approval and eval report, and which agents are paused
(multi-agent-layer-spec.md §3, §2.11.5; plan Task 3.6, GAP-021). A registration is always a new version; nothing is
overwritten. Who may approve or pause is checked by the registry service, not here."""
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


class VersionExists(ValueError):
    pass


class AgentRegistry:
    def __init__(self, pool):
        self.pool = pool

    def _rows(self, sql, args=()):
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(sql, args).fetchall()

    def register(self, definition: dict, *, agent_class: str, by: str, eval_report: dict | None = None) -> None:
        with self.pool.connection() as conn:
            row = conn.execute("""INSERT INTO app.agent_registry (agent_id, version, agent_class, definition, status, proposed_by, eval_report)
                                  VALUES (%s,%s,%s,%s,'proposed',%s,%s) ON CONFLICT DO NOTHING RETURNING agent_id""",
                               (definition["agent_id"], definition["version"], agent_class, Jsonb(definition), by,
                                Jsonb(eval_report) if eval_report else None)).fetchone()
        if row is None:
            raise VersionExists(f"{definition['agent_id']}@{definition['version']} is registered already: a change is a new version")

    def activate(self, agent_id: str, version: str, *, by: str) -> None:
        """The approved version becomes the active one; the one before is retired, and stays readable."""
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("UPDATE app.agent_registry SET status = 'retired' WHERE agent_id = %s AND status = 'active'", (agent_id,))
            conn.execute("""UPDATE app.agent_registry SET status = 'active', approved_by = %s, approved_at = now()
                            WHERE agent_id = %s AND version = %s""", (by, agent_id, version))

    def get(self, agent_id: str, version: str | None = None) -> dict | None:
        rows = self._rows("SELECT * FROM app.agent_registry WHERE agent_id = %s AND version = %s", (agent_id, version)) if version else \
            self._rows("SELECT * FROM app.agent_registry WHERE agent_id = %s AND status = 'active'", (agent_id,))
        return rows[0] if rows else None

    def list(self) -> list[dict]:
        return self._rows("SELECT * FROM app.agent_registry ORDER BY agent_id, proposed_at")

    def pause(self, agent_id: str, *, by: str, reason: str) -> None:
        with self.pool.connection() as conn:
            conn.execute("""INSERT INTO app.agent_paused (agent_id, paused_by, reason) VALUES (%s,%s,%s)
                            ON CONFLICT (agent_id) DO UPDATE SET paused_by = excluded.paused_by, reason = excluded.reason,
                            paused_at = now()""", (agent_id, by, reason))

    def resume(self, agent_id: str, *, by: str) -> None:
        with self.pool.connection() as conn:
            conn.execute("DELETE FROM app.agent_paused WHERE agent_id = %s", (agent_id,))

    def is_paused(self, agent_id: str) -> bool:
        return bool(self._rows("SELECT 1 FROM app.agent_paused WHERE agent_id = %s", (agent_id,)))
