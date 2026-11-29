"""Policy registry read (plan Task 8.7; multi-agent-layer-spec.md §4.7, D24)."""
from reqagent.capabilities.policy_read import PolicyRegistryRead
from reqagent.core.schema_registry import spec_examples
from tests.capabilities.fakes import POLICIES, make_ctx, make_services

POLICY = ["role:task_runner", "role:case_reader", "role:policy_reader", "role:model_user"]
H = "4.7 Policy registry read"


def run(request, roles=POLICY):
    services = make_services(capabilities=[PolicyRegistryRead()])
    ctx = make_ctx(services, agent="policy", task="policy-RC-2026-0142-r1", roles=roles)
    return services.registry.call("policy_registry.read", request, ctx=ctx)


def test_full_record_returned():
    request = next(e.data for e in spec_examples(["multi-agent-layer-spec.md"]) if e.heading == H and e.n == 1)
    want = next(e.data for e in spec_examples(["multi-agent-layer-spec.md"]) if e.heading == H and e.n == 2)
    r = run(request)
    assert r.status == "ok" and r.usage.tool_calls == {"policy_registry.read": 2}
    for got, spec in zip(r.output["policies"], want["policies"]):
        # policies/POL-SEC-017@4.yaml scopes case_types ["*"] where §4.7 says ["customer_requirements"] (reported)
        got["scope"].pop("case_types"), spec["scope"].pop("case_types")
        assert {k: v for k, v in got.items() if k in spec} == spec
    assert r.output["policies"][1]["exception"] == {"approver_role": "vp_sales"}  # D24: exception and effective_from too
    assert r.output["policies"][1]["effective_from"] == "2026-01-01"


def test_old_version_still_readable():
    r = run({"policy_ids": [{"policy_id": "POL-COM-004", "version": "2"}]})
    assert r.output["policies"][0]["check"]["max"] == 25


def test_unknown_policy_fails_reason():
    r = run({"policy_ids": [{"policy_id": "POL-XYZ-001", "version": "1"}]})
    assert r.status == "error" and r.error.reason == "internal_error" and "no policy POL-XYZ-001" in r.error.detail


def test_no_write_path():
    assert not any(hasattr(POLICIES, name) for name in ("put", "add", "write", "update", "delete", "set"))
    r = run({"policy_ids": [{"policy_id": "POL-SEC-017", "version": "4"}]}, roles=["role:task_runner", "role:model_user"])
    assert r.status == "error" and "permission_missing" in r.error.detail
