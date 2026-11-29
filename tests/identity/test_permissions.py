"""Permission check through Cedar (plan Task 4.3; multi-agent-layer-spec.md §2.11)."""
from datetime import timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from reqagent.identity.grants import ROLE_PERMISSIONS, IdentityService
from reqagent.identity.permissions import Permissions, PermissionRefused
from tests.identity.test_grants import LSV_ROLES, T0, Clock

ALL_ROLES = list(ROLE_PERMISSIONS)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def audit():
    return []


@pytest.fixture
def perms(clock, audit):
    return Permissions(IdentityService(signing_key=Ed25519PrivateKey.generate(), clock=clock), audit=audit.append)


def grant(perms, roles=LSV_ROLES, task="task-RC-2026-0142-live-0001"):
    return perms.identity.issue("live_system_verifier", "RC-2026-0142", task, roles=roles, definition_version="1.0.0",
                                expires_at=T0 + timedelta(minutes=5), live_systems=["ticket_system"]).grant_id


@pytest.mark.parametrize("role,action,resource,components",
                         [(r, a, res, c) for r, rows in ROLE_PERMISSIONS.items() for a, res, c in rows])
def test_every_binding_row_allowed(perms, role, action, resource, components):
    """Each row of §2.11.3: the bound components are allowed, and a component outside the binding is refused."""
    g = grant(perms, roles=[role])
    resource = "live_system:ticket_system" if resource == "live_system" else resource
    for c in components:
        assert perms.check(g, action=action, resource=resource, component=c).allowed, (role, c)
    other = "reply_builder"  # binds no permission at all
    assert perms.check(g, action=action, resource=resource, component=other).reason == "wrong_component"


def test_wrong_component_refused_with_reason(perms, audit):
    g = grant(perms)
    d = perms.check(g, action="call", resource="live_system:ticket_system", component="snapshot", target="DLP-482",
                    checked_by="tool_gateway")
    assert not d.allowed and d.reason == "wrong_component"
    assert audit[-1].decision == "refused" and audit[-1].reason == "wrong_component" and audit[-1].component == "snapshot"
    with pytest.raises(PermissionRefused) as e:  # the step runner has no store permission of its own (§2.11.3)
        perms.require(g, action="read", resource="case_parts", component="step_runner", case_id="RC-2026-0142")
    assert e.value.reason == "wrong_component"


def test_permission_missing_without_the_role(perms):
    g = grant(perms)  # the Live System Verifier has no past data or web role
    assert perms.check(g, action="read", resource="past_data_index", component="keyword_search").reason == "permission_missing"
    assert perms.check(g, action="call", resource="public_sources", component="fetcher").reason == "permission_missing"


def test_agents_have_no_write_to_past_data(perms):
    g = grant(perms, roles=ALL_ROLES)
    for resource in ("past_data_index", "case_context", "policy_registry", "agent_directory", "configuration", "case_archive"):
        for component in ("result_writer", "checkpoint_store", "snapshot", "page_store", "step_runner"):
            assert not perms.check(g, action="write", resource=resource, component=component).allowed


def test_other_case_and_expired_grant_refused(perms, clock):
    g = grant(perms)
    assert perms.check(g, action="read", resource="case_parts", component="working_context",
                       case_id="RC-2026-0999").reason == "wrong_case"
    assert perms.check(g, action="write", resource="results", component="result_writer",
                       task_id="task-RC-2026-0142-live-0002").reason == "wrong_case"
    assert perms.check(None, action="write", resource="results", component="result_writer").reason == "no_grant"
    clock.at = T0 + timedelta(minutes=6)
    assert perms.check(g, action="write", resource="results", component="result_writer").reason == "expired"


def test_revoked_grant_refused(perms):
    g = grant(perms)
    perms.identity.revoke(g)
    assert perms.check(g, action="write", resource="results", component="result_writer").reason == "revoked"


def test_live_read_bound_to_tool_gateway_and_connector(perms):
    g = grant(perms)
    for c in ("tool_gateway_call", "connector"):
        assert perms.check(g, action="call", resource="live_system:ticket_system", component=c).allowed
    for c in ("normaliser", "argument_builder", "model_call", "step_runner"):
        assert perms.check(g, action="call", resource="live_system:ticket_system", component=c).reason == "wrong_component"


def test_snapshot_read_by_reply_check_only(perms):
    g = grant(perms)
    assert perms.check(g, action="read", resource="snapshots", component="reply_check", case_id="RC-2026-0142").allowed
    assert perms.check(g, action="read", resource="snapshots", component="model_call").reason == "wrong_component"


def test_separation_of_duties(perms):
    assert perms.person_may("u-agent-2", ["agent_owner"], "approve_agent", author="u-agent-1")
    assert not perms.person_may("u-agent-1", ["agent_owner"], "approve_agent", author="u-agent-1")
    assert not perms.person_may("u-maint-1", ["config_maintainer"], "approve_agent", author="u-maint-2")
    assert perms.person_may("u-rev-1", ["requirement_owner"], "approve_case", author="u-sub-1")
    assert not perms.person_may("u-rev-1", ["requirement_owner", "submitter"], "approve_case", author="u-rev-1")  # M8


def test_pause_by_agent_owner_or_platform_admin(perms):
    assert perms.person_may("u-agent-1", ["agent_owner"], "pause_agent")
    assert perms.person_may("u-admin-1", ["platform_admin"], "pause_agent")
    assert not perms.person_may("u-maint-1", ["config_maintainer"], "pause_agent")


def test_auditor_read_only(perms):
    assert perms.person_may("u-audit-1", ["auditor"], "read")
    for action in ("approve_agent", "pause_agent", "propose_agent", "approve_case"):
        assert not perms.person_may("u-audit-1", ["auditor", "agent_owner"], action, author="u-other")
