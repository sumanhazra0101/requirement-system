"""The flow-check baseline: every scenario through the real orchestrator with every layer fake (gate G1's view)."""
import pytest

from reqagent.stores import records as rec
from tests.conformance.scenario import load_scenario
from tests.orchestrator.driver import drive
from tests.orchestrator.test_runner import _other_case


def _closed():
    sc = _other_case("approve_round1", "RC-2026-0150")
    sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    return sc


SCENARIOS = {"approved": (lambda: load_scenario("approve_round1"), "done"),
             "closed": (_closed, "closed"),
             "depends_on_loop": (lambda: load_scenario("depends_on_loop"), None)}


@pytest.mark.parametrize("name", SCENARIOS)
def test_scenario_with_every_layer_fake(pg, name):
    make, end = SCENARIOS[name]
    sc = make()
    drive(pg, sc)
    case = rec.get_case(pg, sc.case_id)
    if end:
        assert case["state"] == end
    else:  # a dispatch with a depends_on loop is refused at step 3: the run fails, nothing is sent to agents
        assert rec.runs_for_case(pg, sc.case_id)[0]["state"] == "failed"
