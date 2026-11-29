"""Graph state, runner and checkpoints (plan Task O.3)."""
from pathlib import Path

import pytest

from tests.orchestrator.crash import ProcessKilled
import yaml

from reqagent.core import messages as m
from reqagent.orchestrator import state
from reqagent.stores import records as rec
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import Scenario, load_scenario
from tests.orchestrator.driver import drive, package_event, sent, start


@pytest.mark.spec("architecture-overview.md §4.4: the orchestrator never reads or changes content")
def test_state_rejects_content_keys():
    state.check_update({"tasks": {"task-1": {"state": "sent", "attempts": 1}}})
    for bad in ({"text": "We need blocking"}, {"tasks": {"task-1": {"quote": "x"}}}, {"outputs": [{"statement": "x"}]}):
        with pytest.raises(state.ContentInState):
            state.check_update(bad)


def _other_case(name: str, case_id: str) -> Scenario:
    raw = (Path(__file__).resolve().parents[1] / "conformance" / "scenarios" / f"{name}.yaml").read_text()
    return Scenario.model_validate(yaml.safe_load(raw.replace("RC-2026-0142", case_id).replace("tr-4f1c2a9e", "tr-0000beef")))


def test_thread_per_case(pg):
    _, _, runner_a = drive(pg, "approve_round1")
    _, _, runner_b = drive(pg, _other_case("approve_round1", "RC-2026-0143"))
    assert runner_a.state("RC-2026-0142")["case_id"] == "RC-2026-0142"
    assert runner_b.state("RC-2026-0143")["case_id"] == "RC-2026-0143"
    assert rec.get_case(pg, "RC-2026-0142")["state"] == rec.get_case(pg, "RC-2026-0143")["state"] == "done"


@pytest.mark.spec("architecture-overview.md §4.3: work can resume from the records after a crash")
def test_crash_after_step_5_resumes_at_step_6_without_repeating_side_effects(pg):
    sc = load_scenario("approve_round1")
    layers = FakeLayers(sc)
    real_run = layers.consolidation.run
    crashed = []

    def crash_once(cmd):
        if not crashed:
            crashed.append(cmd)
            raise ProcessKilled("process killed")
        return real_run(cmd)

    layers.consolidation.run = crash_once
    sc, layers, runner = start(pg, sc, layers)
    with pytest.raises(ProcessKilled):
        runner.submit(package_event(sc, sc.packages[0]))
    assert len(sent(layers, m.AgentRun)) == 4
    runner.resume(sc.case_id)  # a new process picks the case up from its last checkpoint
    assert len(sent(layers, m.AgentRun)) == 4  # no agent task sent again
    assert len(sent(layers, m.ContextRun)) == 1
    assert runner.pending(sc.case_id)["kind"] == "review"


@pytest.mark.spec("architecture-overview.md §4.4: messages are processed once")
def test_repeated_package_ingested_ignored(pg):
    sc, layers, runner = start(pg, "approve_round1")
    event = package_event(sc, sc.packages[0])
    runner.submit(event)
    runner.submit(event)
    assert len(rec.runs_for_case(pg, sc.case_id)) == 1
    assert len(sent(layers, m.ContextRun)) == 1
