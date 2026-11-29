"""Audit entries for every checked call (multi-agent-layer-spec.md §2.11.4; P.10), kept in Postgres, append-only."""
from datetime import timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from reqagent.identity.grants import IdentityService
from reqagent.identity.permissions import Permissions
from reqagent.stores.agent_audit import AgentAudit
from tests.identity.test_grants import LSV_ROLES, T0, Clock


def test_every_decision_is_kept_in_the_audit_table(pg):
    audit = AgentAudit(pg)
    perms = Permissions(IdentityService(signing_key=Ed25519PrivateKey.generate(), clock=Clock()), audit=audit)
    g = perms.identity.issue("live_system_verifier", "RC-2026-0142", "task-RC-2026-0142-live-0001", roles=LSV_ROLES,
                             definition_version="1.0.0", expires_at=T0 + timedelta(minutes=5), live_systems=["ticket_system"]).grant_id
    perms.check(g, action="call", resource="live_system:ticket_system", component="tool_gateway_call", target="DLP-482",
                checked_by="tool_gateway")
    perms.check(g, action="read", resource="past_data_index", component="keyword_search")
    perms.check(None, action="read", resource="task", component="working_context")
    rows = audit.entries("RC-2026-0142")
    assert [(e.decision, e.reason, e.component) for e in rows] == [("allowed", None, "tool_gateway_call"),
                                                                    ("refused", "permission_missing", "keyword_search")]
    assert rows[0].target == "DLP-482" and rows[0].checked_by == "tool_gateway" and rows[0].grant_id == g
    assert audit.entries("RC-2026-0142", task_id="task-RC-2026-0142-live-0009") == []
    with pg.connection() as conn:
        assert conn.execute("SELECT count(*) FROM app.agent_audit").fetchone()[0] == 3  # the no-grant refusal too
    assert not any(hasattr(audit, name) for name in ("update", "delete", "remove"))  # append-only
