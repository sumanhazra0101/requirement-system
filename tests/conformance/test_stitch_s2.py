"""Stitch S2 (plan Task 7.10): the real context layer replaces its fake behind the real orchestrator. Agents,
consolidation, publisher, review channel and archive are still fakes; the Brain's answers come from a scripted model
gateway (the spec's own items and topics). The orchestrator must do exactly what it does with the fake context layer,
with the tasks the real layer built, fetching every agent_task body from it (architecture-overview.md §3 steps 2-3, 10-11)."""
import pytest

from reqagent.config.loader import load_policies
from reqagent.context.layer import ContextLayer
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.orchestrator import ports
from reqagent.orchestrator.graph import dependency_problem
from reqagent.stores import records as rec
from tests.conformance import contract
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import load_scenario
from tests.conftest import clean
from tests.context import fixtures as fx
from tests.context.fakes import FakeEmbedder, MemoryObjects, ScriptedGateway
from tests.orchestrator import driver

pytestmark = pytest.mark.spec("architecture-overview.md §3 steps 2-3, 10-11")
POLICIES = load_policies(fx.__file__.rsplit("/tests/", 1)[0] + "/policies")
CONTENT = ["For us blocking is a must", "DLP-482 is only about file uploads", "Do we block or only warn for contractors"]


class Recorded:
    """The real context layer, with every command it receives recorded like the fakes record theirs."""

    def __init__(self, layer, layers):
        self.layer, self.layers = layer, layers

    def _got(self, cmd):
        self.layers.received.append(cmd)
        return cmd

    def run(self, cmd):
        return self.layer.run(self._got(cmd))

    def revise(self, cmd):
        return self.layer.revise(self._got(cmd))

    def update(self, cmd):
        return self.layer.update(self._got(cmd))

    def agent_task(self, case_id, task_id):
        return self.layer.agent_task(case_id, task_id)


def real_context(pg, script=None) -> ContextLayer:
    outputs = {ids.output_key(fx.CASE, k, 1, "json"): fx.review_objects()[ids.output_key(fx.CASE, k, 3, "json")] for k in ("brd", "erd")}
    objects = MemoryObjects(fx.package_objects() | fx.review_objects() | outputs)  # the round 1 outputs the fake consolidation names
    return ContextLayer(pool=pg, objects=objects, config=driver.CONFIG, policies=POLICIES,
                        gateway=ScriptedGateway(script or fx.full_script()), embedder=FakeEmbedder())


def with_real_context(pg, scenario, script=None):
    layers = FakeLayers(load_scenario(scenario) if isinstance(scenario, str) else scenario)
    layers.context = Recorded(real_context(pg, script), layers)
    return layers


def flow(pool, layers, runner, case_id) -> dict:
    return {"commands": sorted(type(c).__name__ for c in layers.received),
            "case": rec.transitions(pool, case_id), "run": rec.transitions(pool, ids.run_id(case_id, 1)),
            "events": [e["type"] for e in rec.events_since(pool, case_id, 0)],
            "tasks": sorted((t["task_id"], t["state"], tuple(t["depends_on"])) for t in rec.tasks_for_case(pool, case_id)),
            "case_state": rec.get_case(pool, case_id)["state"], "pending": runner.pending(case_id)}


def test_port_contract_on_real_s2(pg):
    """The real layer answers the specs' own example commands with the right reply types and IDs."""
    layer = real_context(pg)
    assert isinstance(layer, ports.ContextPort)
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.context = layer
    contract.check_all(layers, case_id=fx.CASE, trace_id="tr-4f1c2a9e")
    clean(pg)
    layer = real_context(pg)
    commands = contract.sample_commands(fx.CASE)
    expected = {"run": m.ContextCompleted, "revise": m.ContextCompleted, "update": m.ContextUpdated}
    for method in ("run", "revise", "update"):  # in the order a case meets them; each must succeed, not just reply
        cmd = commands[("context", method)]
        reply = getattr(layer, method)(cmd)
        assert type(reply) is expected[method] and isinstance(reply, contract.ALLOWED_REPLIES[("context", method)]), (method, reply)
        assert (reply.case_id, reply.run_id) == (cmd.case_id, cmd.run_id)
        if method != "update":
            assert [b.task_id for b in reply.agent_tasks] == [t.task_id for t in reply.dispatch.tasks]


def test_g1_still_passes_with_real_s2(pg):
    """The same flow as with the fake context layer: commands, state transitions, events and tasks."""
    _, fake_layers, fake_runner = driver.drive(pg, "approve_round1")
    fake = flow(pg, fake_layers, fake_runner, fx.CASE)
    clean(pg)
    _, layers, runner = driver.drive(pg, "approve_round1", with_real_context(pg, "approve_round1"))
    real = flow(pg, layers, runner, fx.CASE)
    assert real == fake and real["case_state"] == "done" and real["pending"] is None


def test_real_tasks_match_scenario_tasks(pg):
    sc, layers, runner = driver.drive(pg, "approve_round1", with_real_context(pg, "approve_round1"))
    scripted = {t.task_id: t.depends_on for t in sc.rounds[0].context.tasks}
    assert {t["task_id"]: t["depends_on"] for t in rec.tasks_for_case(pg, fx.CASE)} == scripted
    real = layers.context.layer
    runs = driver.sent(layers, m.AgentRun)
    assert sorted(r.task_id for r in runs) == sorted(scripted)
    for r in runs:  # every body the agents got is the one the context layer built and keeps
        assert r.agent_task == real.agent_task(fx.CASE, r.task_id) and r.agent_task.policies is not None
    t4 = next(r for r in runs if r.task_id == "task-RC-2026-0142-live-0001").agent_task
    assert [e.part_id for e in t4.evidence][:2] == ["part_a91f03be_e1_0014", "part_77ad31f0_e1_0094"]
    assert next(r for r in runs if r.task_id == "task-RC-2026-0142-live-0002").released_by == "task-RC-2026-0142-research-0001"
    assert driver.sent(layers, m.ConsolidationRun)[0].open_questions == ["T11-n1"]  # T11 is an open question, not a task
    assert driver.sent(layers, m.ReviewRequest)[0].open_question_ids == ["T11-n1"]
    update = driver.sent(layers, m.ContextUpdate)
    assert len(update) == 1 and rec.get_case(pg, fx.CASE)["state"] == "done"
    assert {r.req_id for r in real.past.lookup(_query()).approved_requirements} == {"FR-02", "FR-04"}


def test_no_content_in_the_orchestrators_records(pg):
    """The agent_task bodies live in case memory; the orchestrator's tables and checkpoints hold IDs and statuses."""
    driver.drive(pg, "approve_round1", with_real_context(pg, "approve_round1"))
    with pg.connection() as conn:
        dumps = [conn.execute(f"SELECT coalesce(string_agg(t::text, ' '), '') FROM app.{table} t").fetchone()[0]
                 for table in ("cases", "runs", "tasks", "events", "failures", "transitions")]
        blobs = b" ".join(bytes(r[0]) for r in conn.execute("SELECT blob FROM langgraph.checkpoint_blobs WHERE blob IS NOT NULL"))
        writes = b" ".join(bytes(r[0]) for r in conn.execute("SELECT blob FROM langgraph.checkpoint_writes WHERE blob IS NOT NULL"))
        kept = conn.execute("SELECT count(*) FROM app.case_tasks").fetchone()[0]
    assert kept == 4
    assert "task-RC-2026-0142-live-0001" in dumps[2] and b"task-RC-2026-0142-live-0001" in blobs + writes  # IDs are there
    for text in CONTENT:
        assert all(text not in d for d in dumps) and text.encode() not in blobs + writes, text


def test_closed_case_never_reaches_past_data(pg):
    """context.update runs only on approval (plan GAP-008): closing finalises the case and writes nothing to past data."""
    sc = load_scenario("approve_round1")
    closed = sc.model_copy(update={"rounds": [sc.rounds[0].model_copy(update={"review": sc.rounds[0].review.model_copy(
        update={"decision": "closed", "close_reason": "Customer paused the project"})})]})
    _, layers, _ = driver.drive(pg, closed, with_real_context(pg, closed))
    assert driver.sent(layers, m.ContextUpdate) == [] and rec.get_case(pg, fx.CASE)["state"] == "closed"
    with pg.connection() as conn:
        assert conn.execute("SELECT count(*) FROM app.past_records").fetchone()[0] == 0


def test_a_dependency_loop_from_the_brain_never_reaches_the_orchestrator(pg):
    """With the fake, two tasks waiting for each other are refused at step 3 (scenario depends_on_loop). The real layer
    breaks a loop the Brain proposes before it builds tasks, so the case goes on."""
    def looped(inputs):
        a = fx.organise_answer()
        a["topics"][0]["needs"][0]["after"] = "T7-n2"  # T4-n1 after T7-n2, T7-n2 after T7-n1, T7-n1 after T4-n1
        a["topics"][1]["needs"][0]["after"] = "T4-n1"
        return a
    _, layers, runner = driver.drive(pg, "approve_round1", with_real_context(pg, "approve_round1", fx.full_script() | {"organise_topics": looped}))
    deps = {t["task_id"]: t["depends_on"] for t in rec.tasks_for_case(pg, fx.CASE)}
    assert dependency_problem(deps) is None and rec.get_case(pg, fx.CASE)["state"] == "done"


def test_context_revise_on_real_layer_is_ready_for_round_3(pg):
    """Arrows 19-22 (rejection, revision plan, context.revise) wait for the orchestrator's revision rounds (plan O.9),
    which refuse a rejection today. Until then: after a real first round, the real layer's reply to the spec's own
    context.revise passes the orchestrator's checks on a context.completed (IDs, agents, dependencies)."""
    _, layers, _ = driver.drive(pg, "approve_round1", with_real_context(pg, "approve_round1"))
    cmd = contract.sample_commands(fx.CASE)[("context", "revise")]
    reply = layers.context.revise(cmd)
    assert isinstance(reply, m.ContextCompleted) and (reply.run_id, reply.case_id) == (cmd.run_id, cmd.case_id)
    known = {t["task_id"]: t["depends_on"] for t in rec.tasks_for_case(pg, fx.CASE)} | {t.task_id: t.depends_on for t in reply.dispatch.tasks}
    assert dependency_problem(known) is None
    assert all(t.agent in driver.CONFIG.limits.task.deadline_minutes for t in reply.dispatch.tasks)
    assert [t.task_id for t in reply.dispatch.tasks] == ["task-RC-2026-0142-live-0004"]  # live-0003 is in use (the command says so)
    assert reply.dispatch.tasks[0].task_id not in {t["task_id"] for t in rec.tasks_for_case(pg, fx.CASE)}


def _query():
    from reqagent.context.schemas import PastDataQuery

    return PastDataQuery(account_id="crm-acc-00731", product_area="GenAI DLP")
