"""Identity service and grants (plan Task 4.2; multi-agent-layer-spec.md §2.10, §2.11.4; D19, GAP-002)."""
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from reqagent.core import ids
from reqagent.identity.grants import GrantRefused, IdentityService

T0 = datetime(2026, 10, 15, 9, 16, 41, tzinfo=timezone.utc)
LSV_ROLES = ["role:task_runner", "role:case_reader", "role:feedback_reader", "role:live_system_reader", "role:model_user",
             "role:safety_check_user"]


class Clock:
    def __init__(self, at=T0):
        self.at = at

    def __call__(self):
        return self.at


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture(params=["memory", "postgres"])
def identity(request, clock):
    pool = request.getfixturevalue("pg") if request.param == "postgres" else None
    return IdentityService(pool, signing_key=Ed25519PrivateKey.generate(), clock=clock)


def issue(identity, task="task-RC-2026-0142-live-0001", minutes=5):
    return identity.issue("live_system_verifier", "RC-2026-0142", task, roles=LSV_ROLES, definition_version="1.0.0",
                          expires_at=T0 + timedelta(minutes=minutes), live_systems=["ticket_system"])


def test_grant_carries_roles_and_component_bindings(identity):
    g = issue(identity)
    assert g.subject == "agent:live_system_verifier" and g.roles == LSV_ROLES
    by = {(p.action, p.resource): p.components for p in g.permissions}
    assert by[("call", "live_system:ticket_system")] == ["tool_gateway_call", "connector"]
    assert by[("write", "results")] == ["result_writer"] and by[("read", "case_brief")] == ["working_context"]
    assert identity.verify(g.grant_id, agent_id="live_system_verifier", case_id="RC-2026-0142",
                           task_id="task-RC-2026-0142-live-0001") == g


def test_grant_expires_at_deadline(identity, clock):
    g = issue(identity)
    clock.at = T0 + timedelta(minutes=5)
    with pytest.raises(GrantRefused) as e:
        identity.verify(g.grant_id)
    assert e.value.reason == "expired"


def test_grant_for_other_task_refused(identity):
    g = issue(identity)
    with pytest.raises(GrantRefused) as e:
        identity.verify(g.grant_id, task_id="task-RC-2026-0142-live-0002")
    assert e.value.reason == "wrong_case"
    with pytest.raises(GrantRefused):
        identity.verify(g.grant_id, case_id="RC-2026-0999")
    with pytest.raises(GrantRefused):
        identity.verify(g.grant_id, agent_id="precedent")


def test_revoked_grant_refused(identity):
    g = issue(identity)
    identity.revoke(g.grant_id, "incident")
    with pytest.raises(GrantRefused) as e:
        identity.verify(g.grant_id)
    assert e.value.reason == "revoked"


def test_unknown_or_forged_grant_refused(identity):
    with pytest.raises(GrantRefused) as e:
        identity.verify("grt-7f2c91")
    assert e.value.reason == "no_grant"
    with pytest.raises(GrantRefused):
        identity.verify(None)
    g = issue(identity)
    other = IdentityService(identity.pool, signing_key=Ed25519PrivateKey.generate(), clock=identity.clock)
    with pytest.raises(GrantRefused) as e:  # same record, but another service's key: the signature fails
        other.verify(g.grant_id)
    assert e.value.reason == "no_grant"


def test_retry_gets_new_grant(identity):
    first, retry = issue(identity), issue(identity)
    assert first.grant_id != retry.grant_id
    identity.revoke(first.grant_id)
    assert identity.verify(retry.grant_id).task_id == first.task_id


def test_policy_agent_grant_scoped_to_round(identity):
    task = ids.policy_task_id("RC-2026-0142", 2)
    g = identity.issue("policy", "RC-2026-0142", task, roles=["role:task_runner", "role:case_reader", "role:policy_reader",
                                                                "role:model_user"],
                       definition_version="1.0.0", expires_at=T0 + timedelta(minutes=10), requested_by="consolidation")
    assert g.task_id == "policy-RC-2026-0142-r2"
    with pytest.raises(GrantRefused):
        identity.verify(g.grant_id, task_id=ids.policy_task_id("RC-2026-0142", 1))


def test_unknown_role_refused(identity):
    with pytest.raises(ValueError):
        identity.issue("x", "RC-2026-0142", "t", roles=["role:past_data_writer"], definition_version="1", expires_at=T0)
