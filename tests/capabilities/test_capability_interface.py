"""The Capability interface and its registry (plan Task A.2; multi-agent-layer-spec.md §4.1, §4.2)."""
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.capabilities.base import Capability, CapabilityRegistry
from reqagent.core import messages as m
from reqagent.observability import tracing
from tests.capabilities.fakes import EchoIn, EchoOut, EchoTool, make_ctx, make_services


@pytest.fixture(scope="module")
def spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


@pytest.fixture
def ctx():
    return make_ctx(make_services(capabilities=[EchoTool()]))


def test_capability_must_declare_models_and_binding():
    class NoModels(Capability):
        call_name, capability, spend, binding = "x.y", "x", None, {"a": None}

        def run(self, inputs, ctx):
            return {}

    class NoBinding(EchoTool):
        call_name = "other.call"
        binding = {}

    class Abstract(Capability):
        call_name, capability, input_model, output_model, spend, binding = "a.b", "a", EchoIn, EchoOut, None, {"a": None}

    with pytest.raises(TypeError, match="does not declare"):
        CapabilityRegistry([NoModels()])
    with pytest.raises(TypeError, match="no binding"):
        CapabilityRegistry([NoBinding()])
    with pytest.raises(TypeError):  # run() not implemented: can't even be made
        Abstract()
    with pytest.raises(ValueError, match="twice"):
        CapabilityRegistry([EchoTool(), EchoTool()])


def test_input_and_output_validated_at_boundary(ctx):
    reg = ctx.services.registry
    bad_in = reg.call("case.search", {"txt": "x"}, ctx=ctx)
    assert bad_in.status == "error" and bad_in.error.reason == "internal_error" and "invalid input" in bad_in.error.detail

    class Liar(EchoTool):
        call_name = "past_data.search"

        def run(self, inputs, ctx):
            return {"text": inputs.text}  # no length

    reg.register(Liar())
    bad_out = reg.call("past_data.search", {"text": "x"}, ctx=ctx)
    assert bad_out.status == "error" and "invalid output" in bad_out.error.detail
    ok = reg.call("case.search", {"text": "four"}, ctx=ctx)
    assert ok.status == "ok" and ok.output == {"text": "four", "length": 4}
    assert ok.usage.tool_calls == {"case.search": 1}


def test_unknown_call_name_refused(ctx):
    r = ctx.services.registry.call("ticket_system.delete_issue", {}, ctx=ctx)
    assert r.status == "error" and r.error.reason == "internal_error" and "unknown call name" in r.error.detail


def test_call_not_in_task_tools_refused(ctx):
    ctx.tools = ["live_system.read"]
    r = ctx.services.registry.call("case.search", {"text": "x"}, ctx=ctx)
    assert r.status == "error" and "not in the task's tools" in r.error.detail


def test_call_without_role_refused():
    services = make_services(capabilities=[EchoTool()])
    ctx = make_ctx(services, roles=["role:task_runner", "role:model_user"])  # no case reader role
    r = services.registry.call("case.search", {"text": "x"}, ctx=ctx)
    assert r.status == "error" and "permission_missing" in r.error.detail


def test_budget_charged_and_refused_with_limit_reached():
    services = make_services(capabilities=[EchoTool()])
    ctx = make_ctx(services, limits=m.Limits(llm_calls=1, loops=0, tool_calls={"case.search": 1}))
    assert services.registry.call("case.search", {"text": "a"}, ctx=ctx).status == "ok"
    second = services.registry.call("case.search", {"text": "b"}, ctx=ctx)
    assert second.status == "error" and second.error.reason == "limit_reached"
    assert ctx.budget.usage.tool_calls == {"case.search": 1}
    assert ctx.budget.remaining().tool_calls == {"case.search": 0}


def test_every_call_writes_span_and_step_io(ctx, spans):
    spans.clear()
    ctx.services.registry.call("case.search", {"text": "hello"}, ctx=ctx)
    names = [s.name for s in spans.get_finished_spans()]
    assert "case.search" in names and "budget_meter" in names
    row = ctx.services.record_step.rows[-1]
    assert row["component"] == "case.search" and row["input_"] == {"text": "hello"} and row["status"] == "ok"
    assert row["output"]["output"] == {"text": "hello", "length": 5}
    span = next(s for s in spans.get_finished_spans() if s.name == "case.search")
    assert "hello" not in str(dict(span.attributes))  # spans carry IDs and counts, never content


def test_failures_map_to_reason_codes(ctx):
    from reqagent.capabilities.base import CapabilityFailed

    calls = ["past_data.search", "live_system.read", "public_sources.search", "public_sources.fetch", "policy_registry.read"]
    for call, reason in zip(calls, ("tool_unavailable", "tool_error", "guardrail_blocked", "limit_reached", "invalid_reply")):
        class Failing(EchoTool):
            call_name = call

            def run(self, inputs, ctx, reason=reason):
                raise CapabilityFailed(reason, "it failed")

        ctx.services.registry.register(Failing())
        r = ctx.services.registry.call(call, {"text": "x"}, ctx=ctx)
        assert r.status == "error" and r.error.reason == reason


def test_every_capability_call_name_has_input_and_output_model():
    from pydantic import BaseModel

    from reqagent.capabilities.catalog import registry
    from reqagent.identity.grants import ROLE_PERMISSIONS

    calls = registry().calls()
    assert set(calls) == {"model.run", "rules.check", "case.search", "past_data.search", "live_system.read", "public_sources.search",
                          "public_sources.fetch", "policy_registry.read", "knowledge.search"}
    granted = {(a, res, c) for rows in ROLE_PERMISSIONS.values() for a, res, comps in rows for c in comps}
    for name, cap in calls.items():
        assert issubclass(cap.input_model, BaseModel) and issubclass(cap.output_model, BaseModel), name
        for component, permission in cap.binding.items():  # each component's permission is bound to it in some role (§2.11.3)
            if permission is not None:
                assert (*permission, component) in granted, (name, component, permission)
        assert (("call", f"capability:{name}", "step_runner")) in granted, name
