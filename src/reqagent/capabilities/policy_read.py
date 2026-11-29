"""Policy registry read: policies by ID and version, full records (multi-agent-layer-spec.md §4.7; plan Task 8.7, D24).
Read-only: the registry object it reads has no write method, and agents have no write role on it."""
from reqagent.capabilities.base import Capability, CapabilityFailed, Ctx
from reqagent.capabilities.schemas import PolicyReadOutput, PolicyReadRequest
from reqagent.core.enums import ReasonCode


class PolicyRegistryRead(Capability):
    call_name = "policy_registry.read"
    capability = "policy_registry_read"
    input_model = PolicyReadRequest
    output_model = PolicyReadOutput
    spend = "tool_call"
    binding = {"policy_registry_read": ("read", "policy_registry")}

    def units(self, inputs):
        return max(1, len(inputs.policy_ids))  # "1 per policy" (§7 limits)

    def run(self, inputs: PolicyReadRequest, ctx: Ctx):
        def read():
            ctx.require("read", "policy_registry", "policy_registry_read", target=",".join(p.policy_id for p in inputs.policy_ids))
            out = []
            for key in inputs.policy_ids:
                try:
                    out.append(ctx.services.policies.get(key.policy_id, key.version).model_dump(mode="json", exclude_none=True))
                except KeyError:
                    raise CapabilityFailed(ReasonCode.internal_error, f"no policy {key.policy_id} version {key.version}") from None
            return {"policies": out}

        return ctx.run_component("policy_registry_read", read, inputs)
