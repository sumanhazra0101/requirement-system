"""Every agent passes the AgentContract (plan Tasks A.3, A.4, 9.7)."""
import pytest

from tests.agents.contract import AgentContract, agent_cases

CASES = agent_cases()


def test_every_agent_is_collected():
    ids = {c.id for c in CASES}
    assert {"PrecedentAgent:precedent", "LiveSystemVerifierAgent:live_system_verifier", "ExternalResearchAgent:external_research",
            "PolicyAgent:policy", "EchoTestAgent:echo_test", "DefinitionAgent:decision_lookup"} <= ids


@pytest.mark.parametrize("check", AgentContract.CHECKS)
@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_every_agent_passes_contract(case, check):
    getattr(AgentContract, check)(case)
