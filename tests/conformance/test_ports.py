"""Layer ports, their fakes and the scenarios that drive them (plan Task O.2)."""
from pathlib import Path

import pytest

from reqagent.core import messages as m
from reqagent.orchestrator import ports
from tests.conformance import contract
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import load_scenario

SCENARIOS = sorted((Path(__file__).parent / "scenarios").glob("*.yaml"))


@pytest.fixture
def layers():
    return FakeLayers(load_scenario("approve_round1"))


def test_scenarios_validate():
    assert SCENARIOS
    for path in SCENARIOS:
        load_scenario(path.stem)


def test_fakes_implement_every_port(layers):
    for name, protocol in ports.PORTS.items():
        assert isinstance(getattr(layers, name), protocol), name


def test_each_port_contract_on_fake(layers):
    contract.check_all(layers, case_id="RC-2026-0142", trace_id="tr-4f1c2a9e")


def test_fakes_record_messages(layers):
    contract.check_all(layers, case_id="RC-2026-0142", trace_id="tr-4f1c2a9e")
    sent = [type(msg) for msg in layers.received]
    assert m.ContextRun in sent and m.AgentRun in sent and m.ArchiveWrite in sent
