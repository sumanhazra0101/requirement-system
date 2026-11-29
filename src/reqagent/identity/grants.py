"""Identity service: one identity per agent and service, and a short-lived access grant per task
(multi-agent-layer-spec.md §2.10, §2.11.4; plan Task 4.2, decisions D19 and GAP-002).

A grant is a PyJWT EdDSA token whose `jti` is the grant ID and whose `exp` is the task's deadline. Its record is kept in
`app.grants` (or in memory when no pool is given, for tests); a revocation goes to `app.revoked_grants`. agent.run
carries only the grant ID; every target looks the grant up and verifies it again. The signing key comes from the secret
store (`grant_signing_key`, a PEM Ed25519 key) or is generated for the life of the process; it is never in a file."""
import secrets
from datetime import datetime, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.agents.schemas import AccessGrant, Permission

SERVICE_IDENTITIES = ("svc:gateway", "svc:ingestion", "svc:context", "svc:orchestrator", "svc:consolidation",
                      "svc:publisher", "svc:review")
ISSUER = "identity_service"

# Role -> (action, resource, components that may use it). Components have their plain names (plan Appendix F).
# config/cedar/agents.cedar enforces the same table; tests/identity keeps the two in step.
ROLE_PERMISSIONS: dict[str, list[tuple[str, str, tuple[str, ...]]]] = {
    "role:task_runner": [
        ("read", "agent_directory", ("task_intake", "prompt_builder", "filter", "tool_resolver", "allow_list_filter")),
        ("read", "task", ("working_context",)),
        ("read", "checkpoints", ("task_intake", "checkpoint_store")),
        ("write", "checkpoints", ("checkpoint_store",)),
        ("write", "results", ("result_writer",)),
        ("read", "results", ("result_writer",)),  # its own task's: a retry after the result was written keeps that one
        ("emit", "orchestrator_events", ("result_writer",)),
        ("write", "trace", ("trace_emitter",)),
        ("call", "capability:rules.check", ("step_runner",)),
    ],
    "role:case_reader": [
        ("read", "case_brief", ("working_context",)),
        ("read", "case_parts", ("working_context",)),
        ("read", "case_index", ("keyword_search", "vector_search")),
        ("read", "results", ("working_context",)),  # only the result keys the grant lists (D15)
        ("call", "capability:case.search", ("step_runner",)),
    ],
    "role:feedback_reader": [("read", "review_feedback", ("working_context",))],
    "role:past_data_reader": [
        ("read", "past_data_index", ("keyword_search", "vector_search")),
        ("call", "capability:past_data.search", ("step_runner",)),
    ],
    "role:live_system_reader": [
        ("call", "live_system", ("tool_gateway_call", "connector")),  # bound to both (D21)
        ("write", "snapshots", ("snapshot",)),
        ("read", "snapshots", ("reply_check",)),  # its own task only (D20)
        ("call", "capability:live_system.read", ("step_runner",)),
    ],
    "role:web_reader": [
        ("call", "public_sources", ("search", "fetcher")),
        ("write", "pages", ("page_store",)),
        ("read", "pages", ("reply_check",)),  # D20
        ("call", "capability:public_sources.search", ("step_runner",)),
        ("call", "capability:public_sources.fetch", ("step_runner",)),
    ],
    "role:policy_reader": [
        ("read", "policy_registry", ("policy_registry_read",)),
        ("call", "capability:policy_registry.read", ("step_runner",)),
    ],
    "role:model_user": [
        ("call", "model_gateway", ("model_call", "rerank")),
        ("call", "capability:model.run", ("step_runner",)),
    ],
    "role:safety_check_user": [("call", "guardrails", ("content_check", "page_check"))],
    "role:knowledge_reader": [  # plan Task K.8, D33: knowledge.search; the collection's `readers` must also list the agent
        ("read", "knowledge_index", ("keyword_search", "vector_search")),
        ("call", "capability:knowledge.search", ("step_runner",)),
    ],
}
TASK_SCOPED = {"task", "checkpoints", "results", "trace", "orchestrator_events"}


class GrantRefused(PermissionError):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason


def agent_identity(agent_id: str) -> str:
    return f"agent:{agent_id}"


def permissions_for(roles: list[str], *, case_id: str, task_id: str, live_systems=(), feedback_ids=()) -> list[Permission]:
    out = []
    for role in roles:
        if role not in ROLE_PERMISSIONS:
            raise ValueError(f"unknown role {role}")
        for action, resource, components in ROLE_PERMISSIONS[role]:
            if resource == "live_system":
                out += [Permission(action=action, resource=f"live_system:{s}", scope={"read_only": True}, components=list(components))
                        for s in live_systems]
                continue
            scope = task_id if resource in TASK_SCOPED else {"feedback_ids": list(feedback_ids)} \
                if resource == "review_feedback" else {"case_id": case_id}
            out.append(Permission(action=action, resource=resource, scope=scope, components=list(components)))
    return out


def _now() -> datetime:
    return datetime.now(timezone.utc)


class IdentityService:
    def __init__(self, pool=None, *, signing_key: Ed25519PrivateKey | None = None, clock=_now):
        self.pool = pool
        self.clock = clock
        self._key = signing_key or _key_from_secrets() or Ed25519PrivateKey.generate()
        self._public = self._key.public_key()
        self._grants: dict[str, dict] = {}  # without a pool: grant_id -> {token, doc}
        self._revoked: set[str] = set()

    def issue(self, agent_id: str, case_id: str, task_id: str, *, roles: list[str], definition_version: str,
              expires_at: datetime, live_systems=(), feedback_ids=(), readable_results=(),
              requested_by: str = "orchestrator") -> AccessGrant:
        now = self.clock()
        grant = AccessGrant(grant_id=f"grt-{secrets.token_hex(8)}", subject=agent_identity(agent_id),
                            definition_version=definition_version, case_id=case_id, task_id=task_id, roles=list(roles),
                            permissions=permissions_for(roles, case_id=case_id, task_id=task_id, live_systems=live_systems,
                                                        feedback_ids=feedback_ids),
                            readable_results=list(readable_results), issued_at=now, expires_at=expires_at,
                            issued_by=ISSUER, requested_by=requested_by)
        doc = grant.model_dump(mode="json")
        token = jwt.encode({"jti": grant.grant_id, "sub": grant.subject, "exp": int(expires_at.timestamp()), "grant": doc},
                           self._key, algorithm="EdDSA")
        if self.pool is None:
            self._grants[grant.grant_id] = {"token": token}
        else:
            with self.pool.connection() as conn:
                conn.execute("""INSERT INTO app.grants (grant_id, subject, case_id, task_id, token, grant_doc, expires_at)
                                VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                             (grant.grant_id, grant.subject, case_id, task_id, token, Jsonb(doc), expires_at))
        return grant

    def revoke(self, grant_id: str, reason: str = "") -> None:
        if self.pool is None:
            self._revoked.add(grant_id)
            return
        with self.pool.connection() as conn:
            conn.execute("INSERT INTO app.revoked_grants (grant_id, reason) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                         (grant_id, reason))

    def _lookup(self, grant_id: str) -> tuple[str | None, bool]:
        if self.pool is None:
            row = self._grants.get(grant_id)
            return (row["token"] if row else None), grant_id in self._revoked
        with self.pool.connection() as conn:
            row = conn.cursor(row_factory=dict_row).execute(
                """SELECT g.token, r.grant_id IS NOT NULL AS revoked FROM app.grants g
                   LEFT JOIN app.revoked_grants r USING (grant_id) WHERE g.grant_id = %s""", (grant_id,)).fetchone()
        return (row["token"], row["revoked"]) if row else (None, False)

    def verify(self, grant_id: str | None, *, agent_id: str | None = None, case_id: str | None = None,
               task_id: str | None = None) -> AccessGrant:
        """The grant, if it is valid for this agent, case and task now. Raises GrantRefused with its reason."""
        if not grant_id:
            raise GrantRefused("no_grant")
        token, revoked = self._lookup(grant_id)
        if token is None:
            raise GrantRefused("no_grant", grant_id)
        try:  # the expiry is checked against this service's clock, below
            claims = jwt.decode(token, self._public, algorithms=["EdDSA"], options={"verify_exp": False, "require": ["jti", "exp"]})
        except jwt.InvalidTokenError as e:
            raise GrantRefused("no_grant", f"bad signature: {e}") from None
        grant = AccessGrant.model_validate(claims["grant"])
        if claims["jti"] != grant_id or grant.grant_id != grant_id:
            raise GrantRefused("no_grant", "the token is for another grant")
        if revoked:
            raise GrantRefused("revoked", grant_id)
        if self.clock() >= grant.expires_at:
            raise GrantRefused("expired", grant_id)
        if agent_id and grant.subject != agent_identity(agent_id):
            raise GrantRefused("wrong_case", f"issued to {grant.subject}")
        if (case_id and grant.case_id != case_id) or (task_id and grant.task_id != task_id):
            raise GrantRefused("wrong_case", f"issued for {grant.case_id} {grant.task_id}")
        return grant


def _key_from_secrets() -> Ed25519PrivateKey | None:
    try:
        from reqagent.core.settings import get_secret
        pem = get_secret("grant_signing_key")
    except Exception:  # noqa: BLE001 - no keychain in this environment: a key for this process
        return None
    return serialization.load_pem_private_key(pem.encode(), password=None) if pem else None

