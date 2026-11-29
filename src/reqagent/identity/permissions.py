"""Permission check through Cedar (multi-agent-layer-spec.md §2.11; plan Task 4.3, decisions D15, D20, D21).

Every call to a store, gateway or service carries the grant ID and the calling component. The target asks `check`,
which refuses with the spec's reasons: `no_grant`, `expired` (and `revoked`), `wrong_case`, `wrong_component`,
`permission_missing`. Each decision is also written as an audit entry by the system that checked it."""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import cedarpy

from reqagent.agents.schemas import AccessGrant, AuditEntry
from reqagent.identity.grants import GrantRefused, IdentityService

CEDAR = Path(__file__).resolve().parents[3] / "config" / "cedar"
PROTECTED = ("case_context", "past_data_index", "policy_registry", "agent_directory", "configuration", "case_archive")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str | None = None


class PermissionRefused(PermissionError):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


def _uid(type_: str, id_: str) -> dict:
    return {"__entity": {"type": type_, "id": id_}}


def _resource_entities(resource: str) -> list[dict]:
    parents = []
    if ":" in resource and not resource.startswith("capability:"):
        parents.append(_uid("Resource", resource.split(":", 1)[0]))  # live_system:ticket_system in live_system
    if resource in PROTECTED:
        parents.append(_uid("Resource", "protected"))
    return [{"uid": _uid("Resource", resource), "attrs": {}, "parents": parents}] + \
        [{"uid": p, "attrs": {}, "parents": []} for p in parents]


class Permissions:
    def __init__(self, identity: IdentityService, *, audit=None, policies_dir: Path = CEDAR):
        self.identity = identity
        self.audit = audit or (lambda entry: None)
        self.agent_policies = (policies_dir / "agents.cedar").read_text()
        self.people_policies = (policies_dir / "people.cedar").read_text()

    def _cedar(self, grant: AccessGrant, action: str, resource: str, component: str, check_component: bool) -> bool:
        principal = grant.subject.removeprefix("agent:")
        entities = [{"uid": _uid("Agent", principal), "attrs": {}, "parents": [_uid("Role", r) for r in grant.roles]}] + \
            [{"uid": _uid("Role", r), "attrs": {}, "parents": []} for r in grant.roles] + _resource_entities(resource)
        request = {"principal": f'Agent::"{principal}"', "action": f'Action::"{action}"', "resource": f'Resource::"{resource}"',
                   "context": {"component": component, "check_component": check_component}}
        return cedarpy.is_authorized(request, self.agent_policies, entities).allowed

    def check(self, grant_id: str | None, *, action: str, resource: str, component: str, case_id: str | None = None,
              task_id: str | None = None, target: str | None = None, checked_by: str = "agents_layer") -> Decision:
        """Allowed, or refused with its reason. case_id and task_id are the scope the call touches."""
        grant = None
        try:
            grant = self.identity.verify(grant_id)
            if (case_id and case_id != grant.case_id) or (task_id and task_id != grant.task_id):
                raise GrantRefused("wrong_case", f"the grant is for {grant.case_id} {grant.task_id}")
            if not self._cedar(grant, action, resource, component, check_component=False):
                decision = Decision(False, "permission_missing")
            elif not self._cedar(grant, action, resource, component, check_component=True):
                decision = Decision(False, "wrong_component")
            else:
                decision = Decision(True)
        except GrantRefused as e:
            decision = Decision(False, e.reason)
        self.audit(AuditEntry(at=datetime.now(timezone.utc), subject=grant.subject if grant else "unknown", grant_id=grant_id,
                              component=component, action=action, resource=resource, target=target,
                              case_id=case_id or (grant.case_id if grant else None), task_id=task_id or (grant.task_id if grant else None),
                              decision="allowed" if decision.allowed else "refused", reason=decision.reason, checked_by=checked_by))
        return decision

    def require(self, grant_id: str | None, **kw) -> None:
        decision = self.check(grant_id, **kw)
        if not decision.allowed:
            raise PermissionRefused(decision.reason, f"{kw.get('component')} {kw.get('action')} {kw.get('resource')}")

    def person_may(self, person_id: str, roles: list[str], action: str, resource: str = "any", *, author: str | None = None) -> bool:
        """People's roles around an agent (§2.11.5): approvals, pausing, auditing, with separation of duties."""
        entities = [{"uid": _uid("Person", person_id), "attrs": {}, "parents": [_uid("Role", r) for r in roles]}] + \
            [{"uid": _uid("Role", r), "attrs": {}, "parents": []} for r in roles] + \
            [{"uid": _uid("Resource", resource), "attrs": {}, "parents": []}]
        context = {"author": _uid("Person", author)} if author else {}
        if author:
            entities.append({"uid": _uid("Person", author), "attrs": {}, "parents": []} if author != person_id else entities[0])
        request = {"principal": f'Person::"{person_id}"', "action": f'Action::"{action}"', "resource": f'Resource::"{resource}"',
                   "context": context}
        return cedarpy.is_authorized(request, self.people_policies, _dedupe(entities)).allowed


def _dedupe(entities: list[dict]) -> list[dict]:
    seen, out = set(), []
    for e in entities:
        key = (e["uid"]["__entity"]["type"], e["uid"]["__entity"]["id"])
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out
