"""Agent and capability schemas from the multi-agent spec (plan Task A.1)."""
import pytest

from reqagent.agents import schemas as s
from reqagent.core import schema_registry as reg
from reqagent.core.enums import ReasoningMode

SPEC = "multi-agent-layer-spec.md"


def test_examples_claimed_multi_agent():
    report = reg.check(SPEC)
    assert report.unclaimed == [] and report.invalid == [], report
    assert report.claimed == 71 and report.skipped == 0


def test_four_spec_agent_definitions_validate():
    defs = [e.data for e in reg.spec_examples([SPEC]) if isinstance(e.data, dict) and "plan" in e.data and "agent_id" in e.data]
    assert sorted(d["agent_id"] for d in defs) == ["external_research", "live_system_verifier", "policy", "precedent"]
    for d in defs:
        s.AgentDefinition.model_validate(d)


def test_reasoning_mode_enum():
    assert {m.value for m in ReasoningMode} == {"structured", "internal", "off"}
    with pytest.raises(ValueError):
        s.StepReasoning(mode="chain_of_thought")


def test_step_calls_exactly_one_thing():
    with pytest.raises(ValueError):
        s.Step(step_id="S1", name="x", capability="rule_engine", op="coverage", call="case.search")
    with pytest.raises(ValueError):
        s.Step(step_id="S1", name="x", capability="rule_engine")
