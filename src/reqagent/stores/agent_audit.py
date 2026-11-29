"""The agents' audit log in Postgres (multi-agent-layer-spec.md §2.11.4; P.10): every permission decision, allowed or
refused, as the checking system wrote it. Append-only. It is the `audit` callback of identity.permissions.Permissions:

    Permissions(identity, audit=AgentAudit(pool))"""
from psycopg.types.json import Jsonb

from reqagent.agents.schemas import AuditEntry


class AgentAudit:
    def __init__(self, pool):
        self.pool = pool

    def __call__(self, entry: AuditEntry) -> None:
        # ponytail: one insert per checked call, on the caller's thread; batch them if the checks ever show in latency
        with self.pool.connection() as conn:
            conn.execute("INSERT INTO app.agent_audit (at, case_id, task_id, grant_id, decision, entry) VALUES (%s,%s,%s,%s,%s,%s)",
                         (entry.at, entry.case_id, entry.task_id, entry.grant_id, entry.decision, Jsonb(entry.model_dump(mode="json"))))

    def entries(self, case_id: str, task_id: str | None = None) -> list[AuditEntry]:
        with self.pool.connection() as conn:
            rows = conn.execute("SELECT entry FROM app.agent_audit WHERE case_id = %s AND (%s::text IS NULL OR task_id = %s) "
                                "ORDER BY audit_id", (case_id, task_id, task_id)).fetchall()
        return [AuditEntry.model_validate(r[0]) for r in rows]
