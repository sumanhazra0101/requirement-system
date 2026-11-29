"""Stitch S4 (plan Task 10.12): the real consolidation layer replaces its fake behind the real orchestrator. Context,
agents, publisher, review channel and archive are still fakes. Case memory holds what the context layer would have left
(topics, items, tasks, the open question) and the case store holds the four result documents the fake agents name, all
from the consolidation spec's worked example; the drafter's and critic's answers come from a scripted model gateway, and
the Policy Agent is a fake. The orchestrator must do exactly what it does with the fake consolidation layer
(architecture-overview.md §3 steps 6-7, 7a-7d, 14-15; §4.10)."""
from datetime import datetime, timezone

import pytest

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.orchestrator import ports
from reqagent.orchestrator.graph import outputs_problem
from reqagent.stores import records as rec
from tests.conformance import contract
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import load_scenario
from tests.conftest import clean
from tests.consolidation import fixtures as fx
from tests.consolidation.test_layer import World, _hold_world, _resume
from tests.orchestrator import driver

pytestmark = pytest.mark.spec("architecture-overview.md §3 steps 6-7, 7a-7d, 14-15; §4.10")
CASE = fx.CASE


class Recorded:
    """The real consolidation layer, with every command it receives recorded like the fakes record theirs."""

    def __init__(self, layer, layers):
        self.layer, self.layers = layer, layers

    def _got(self, cmd):
        self.layers.received.append(cmd)
        return cmd

    def run(self, cmd):
        return self.layer.run(self._got(cmd))

    def resume(self, cmd):
        return self.layer.resume(self._got(cmd))

    def finalize(self, cmd):
        return self.layer.finalize(self._got(cmd))


def with_real_consolidation(world, scenario):
    layers = FakeLayers(load_scenario(scenario) if isinstance(scenario, str) else scenario)
    layers.consolidation = Recorded(world.layer, layers)
    return layers


def flow(pool, layers, runner) -> dict:
    return {"commands": sorted(type(c).__name__ for c in layers.received),
            "case": rec.transitions(pool, CASE), "run": rec.transitions(pool, ids.run_id(CASE, 1)),
            "events": [e["type"] for e in rec.events_since(pool, CASE, 0)],
            "tasks": sorted((t["task_id"], t["state"], tuple(t["depends_on"])) for t in rec.tasks_for_case(pool, CASE)),
            "case_state": rec.get_case(pool, CASE)["state"], "pending": runner.pending(CASE)}


def _closed():
    sc = load_scenario("approve_round1")
    return sc.model_copy(update={"rounds": [sc.rounds[0].model_copy(update={"review": sc.rounds[0].review.model_copy(
        update={"decision": "closed", "close_reason": "Customer paused the project."})})]})


def test_port_contract_on_real_s4(pg):
    """The same contract checks as O.2 with the real layer, then each command in the order a case meets them must
    succeed, not just reply, and pass the orchestrator's own checks on a consolidation.completed."""
    world = World(pg)
    assert isinstance(world.layer, ports.ConsolidationPort)
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.consolidation = world.layer
    contract.check_all(layers, case_id=CASE, trace_id="tr-4f1c2a9e")
    clean(pg)
    world = World(pg)
    run = contract.sample_commands(CASE)[("consolidation", "run")]
    done = world.layer.run(run)
    assert type(done) is m.ConsolidationCompleted and not done.final
    assert (done.case_id, done.run_id) == (run.case_id, run.run_id) and outputs_problem(done.outputs) is None
    final = world.layer.finalize(m.ConsolidationFinalize.model_validate(
        fx.spec("6. Closing a case: `consolidation.finalize`#1") | {"round": 1, "basis": [o.model_dump(include={"kind", "key"}) for o in done.outputs]}))
    assert type(final) is m.ConsolidationCompleted and final.final and final.case_id == CASE and outputs_problem(final.outputs) is None


def test_g1_still_passes_with_real_s4(pg):
    """The same flow as with the fake consolidation layer: commands, state transitions, events and tasks."""
    _, fake_layers, fake_runner = driver.drive(pg, "approve_round1")
    fake = flow(pg, fake_layers, fake_runner)
    clean(pg)
    world = World(pg)
    _, layers, runner = driver.drive(pg, "approve_round1", with_real_consolidation(world, "approve_round1"))
    real = flow(pg, layers, runner)
    assert real == fake and real["case_state"] == "done" and real["pending"] is None
    [request] = driver.sent(layers, m.PublishRequest)[:1]
    assert [d.content_sha256 for d in request.documents] == [world.objects.json(d.key)["content_sha256"] for d in request.documents]
    review = driver.sent(layers, m.ReviewRequest)[0]
    assert review.review_pack_key == ids.review_pack_key(CASE, 1) and [f.req_id for f in review.policy_flags] == ["FR-07"]


def test_real_hold_on_seeded_personal_data(pg):
    """Arrows 10-13 with the real Guardrails check and hold, at the port: the hold names classes and locations only, and
    after the owner's decision the resumed round passes the orchestrator's checks on a consolidation.completed."""
    world = _hold_world(pg)
    run = contract.sample_commands(CASE)[("consolidation", "run")]
    held = world.layer.run(run)
    assert isinstance(held, m.ConsolidationHeld) and isinstance(held, contract.ALLOWED_REPLIES[("consolidation", "run")])
    assert held.case_id == CASE and [(f.class_, f.req_id) for f in held.findings] == [("personal_data", "FR-07")]
    assert "@" not in held.model_dump_json()
    done = world.layer.resume(_resume(held, "fix", comment="Use the person's token, not the address."))
    assert type(done) is m.ConsolidationCompleted and done.run_id == run.run_id and outputs_problem(done.outputs) is None


def test_real_hold_through_the_orchestrator(pg):
    """Arrows 10-13 with the real layer: it holds on seeded personal data, the owner decides every finding (allow, with a
    reason), consolidation resumes, and the case goes on to review and approval."""
    world = _hold_world(pg)
    layers = with_real_consolidation(world, "approve_round1")
    sc, layers, runner = driver.start(pg, "approve_round1", layers)
    runner.submit(driver.package_event(sc, sc.packages[0]))
    pending = runner.pending(CASE)
    assert pending["kind"] == "hold" and pending["finding_ids"]
    decided = m.GuardrailReviewDecided(event="guardrail.review.decided", case_id=CASE, hold_id=pending["hold_id"],
                                       decided_by="u-priv-1", role=pending["owner_role"], decided_at=datetime.now(timezone.utc),
                                       decisions=[m.FindingDecision(finding_id=f, decision="allow", reason="A fictional test value.")
                                                  for f in pending["finding_ids"]])
    layers.hold_decisions[pending["hold_id"]] = decided  # where the owner's decision is kept (the review service, live)
    runner.resume_hold(CASE, decided)
    while (p := runner.pending(CASE)) and p["kind"] == "review":
        runner.resume_with(CASE, layers.review_decision(p["round"], p["review_id"], p["run_id"]))
    events = [e["type"] for e in rec.events_since(pg, CASE, 0)]
    assert {"consolidation.held", "guardrail.review.request", "consolidation.resume"} <= set(events)
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_real_finalize_for_close_scenario(pg):
    """Arrows 27-28: closing finalises the case as it stands, with the real layer, and no model call."""
    _, fake_layers, fake_runner = driver.drive(pg, _closed())
    fake = flow(pg, fake_layers, fake_runner)
    clean(pg)
    world = World(pg)
    _, layers, runner = driver.drive(pg, _closed(), with_real_consolidation(world, _closed()))
    real = flow(pg, layers, runner)
    assert real == fake and real["case_state"] == "closed"
    [fin] = driver.sent(layers, m.ConsolidationFinalize)
    assert [b.key for b in fin.basis] == [ids.output_key(CASE, k, 1, "json") for k in ("brd", "erd")]
    closed = [r for r in driver.sent(layers, m.PublishRequest) if r.mode == "closed"][0]
    for d in closed.documents:
        doc = world.objects.json(d.key)
        assert d.version == "final" and doc["status"] == "closed_not_approved" and d.content_sha256 == doc["content_sha256"]
    assert len(world.gateway.calls) == 6  # round 1's 3 drafts, 2 fix passes and the critic: finalize made none
