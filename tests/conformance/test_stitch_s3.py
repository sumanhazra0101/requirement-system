"""Gate GA and Stitch S3 (plan Tasks A.5, 9.8): the real multi-agent layer replaces its fake behind the real orchestrator.

Context, consolidation, publisher, review channel and archive are still the conformance fakes; the context fake hands out
the context spec's own agent_task bodies for T4, T7-n1, T7-n2 and T9. The agents run for real: real grants and Cedar
checks, the object store on LocalStack, step records in Postgres, the mock ticket system over MCP, the Guardrails
Service, generated fixture pages on localhost, and the model steps M1-M5 on scripted model answers (no live API)."""
import copy
import json
from datetime import datetime, timezone

import pytest

from reqagent.agents.layer import AgentsLayer, build_services
from reqagent.agents.schemas import TermMeaningResult, VerdictsResult
from reqagent.capabilities.schemas import ModelResponse
from reqagent.capabilities.web import content_extractor
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.schema_registry import spec_examples
from reqagent.guardrails.service import Guardrails
from reqagent.identity.grants import IdentityService
from reqagent.orchestrator import ports
from reqagent.stores import records as rec
from reqagent.stores.objects import ObjectStore
from tests.capabilities.fakes import CONFIG, FACTS, POLICIES, Clock, FakeIndex
from tests.capabilities.web_fixture import PAGES, fixture_site
from tests.conformance import contract
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import load_scenario
from tests.conftest import clean
from tests.orchestrator import driver

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §3 steps 4-5, §4.5, §4.7")]
CASE = "RC-2026-0142"
T4, T7, T7B, T9 = (f"task-{CASE}-live-0001", f"task-{CASE}-research-0001", f"task-{CASE}-live-0002", f"task-{CASE}-past-0001")
MA = "multi-agent-layer-spec.md"


def _ex(heading, n, f=MA):
    return copy.deepcopy(next(e.data for e in spec_examples([f]) if e.heading == heading and e.n == n))


BODIES = {d["task_id"]: d for d in (copy.deepcopy(e.data) for e in spec_examples(["context-layer-spec.md"]))
          if isinstance(d, dict) and "need" in d and "reply_schema" in d}
BODIES[T4] = _ex("2.1 A1 Task intake", 1)["body"]["agent_task"]
CASE_PARTS = {"part_4be1c09d_e1_0063": "As we agreed last quarter, logging is fine for internal tools.",
              "part_77ad31f0_e1_0201": "Logging is on for all internal tools since August.",
              "part_a91f03be_e1_0031": "Internal tools: see section 4.",
              "part_4be1c09d_e1_0101": "Does your engine also cover the new Copilot Workspace plugin?",
              "part_4be1c09d_e1_0122": "Is Copilot Workspace tracked in DLP-517?"}


class EvidenceModel:
    """The model gateway's interface: answers each template by which evidence part the prompt carries."""

    def __init__(self, answers: list[tuple[str, str, dict]]):
        self.answers, self.requests = answers, []

    def complete(self, req):
        self.requests.append(req)
        user = " ".join(msg.content for msg in req.messages)
        name = req.output_schema_id.removeprefix("reqagent.step.").split("/")[0]
        answer = next(a for marker, tpl, a in self.answers if tpl == name and marker in user)
        return ModelResponse(raw_output=json.dumps(answer), model_ref="scripted", tokens_in=10, tokens_out=10, latency_ms=1)


def model(base: str) -> EvidenceModel:
    blocks = content_extractor("u", f"<html><body>{PAGES['workspace-plugin.html'][1]}</body></html>".encode()).blocks
    first, second = blocks[0].block_id, blocks[1].block_id
    dlp517 = {"reasoning": {"steps": [{"n": 1, "thought": "The description says \"evaluate blocking for coding-assistant plugins\".",
                                       "refs": ["record.description", "part_4be1c09d_e1_0122"]}],
                            "conclusion": "part_4be1c09d_e1_0122 supports."},
              "verdicts": [{"part_id": "part_4be1c09d_e1_0122", "verdict": "supports", "reason": "DLP-517 covers coding-assistant plugins.",
                            "record_field": "description", "quote": "evaluate blocking for coding-assistant plugins",
                            "reasoning_steps": [1]}], "values": {}}
    draft = {"meaning": "A plugin that lets a coding assistant work across a whole code repository from the developer's editor.",
             "meaning_in_this_case": "The customer asks whether DLP enforcement covers this plugin.",
             "sentences": [{"text": "A plugin that works across a whole repository.", "source_id": "src-1", "block_id": first,
                            "quote": "The plugin gives the assistant access to the full repository"},
                           {"text": "It sends repository content to the assistant service.", "source_id": "src-1", "block_id": second,
                            "quote": "sends repository content to the assistant service"}],
             "verdicts": [{"part_id": "part_4be1c09d_e1_0101", "verdict": "not_related", "reason": "The part asks a question.",
                           "source_ids": ["src-1"]}], "values": {}}
    return EvidenceModel([
        ("part_a91f03be_e1_0014", "live_statement_check", json.loads(_ex("4.3 Model step", 4)["raw_output"])),
        ("part_4be1c09d_e1_0122", "live_statement_check", dlp517),
        ("part_4be1c09d_e1_0063", "precedent_match", _ex("6.1 Precedent Agent (`precedent`)", 5)),
        ("Copilot", "research_query_plan", {"queries": ["Copilot Workspace plugin"]}),
        ("Copilot", "research_draft", draft)])


def _clear_case_objects():
    """LocalStack keeps objects across tests while Postgres is emptied: start each test without this case's objects."""
    from reqagent.stores.objects import s3_client

    client, bucket = s3_client(), ObjectStore.physical("reqagent-cases")
    if bucket not in {b["Name"] for b in client.list_buckets().get("Buckets", [])}:
        return  # this test database's bucket isn't made yet: nothing to clear
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=f"case/{CASE}/"):
        for obj in page.get("Contents", []):
            client.delete_object(Bucket=bucket, Key=obj["Key"])


@pytest.fixture
def world(pg, tmp_path):
    _clear_case_objects()
    made = []

    def build(clock=None, connectors=None):
        with_site = fixture_site(tmp_path)
        base, web = with_site.__enter__()
        made.append(with_site)
        config = CONFIG if connectors is None else CONFIG.model_copy(update={"connectors": connectors})
        rows = [{"case_id": CASE, "part_id": p, "source": "call_globex_2026-10-14.mp3", "kind": "audio_clip", "text": t}
                for p, t in CASE_PARTS.items()]
        services = build_services(pg, config, policies=POLICIES, model=model(base), guardrails=Guardrails(None, config=CONFIG),
                                  indexes={"case": FakeIndex(rows, "part_id"), "past_data": FakeIndex([], "record_id")},
                                  case_facts=lambda case_id: FACTS, web=web, clock=clock or (lambda: datetime.now(timezone.utc)),
                                  identity=IdentityService(pg, clock=clock) if clock else None)
        made.append(services.tools)
        return AgentsLayer(services)

    yield build
    for x in made:
        x.close() if hasattr(x, "close") else x.__exit__(None, None, None)


class Recorded:
    """The real agents layer behind the port, with each command recorded as the fakes record theirs."""

    def __init__(self, layer, layers):
        self.layer, self.layers = layer, layers

    def run(self, cmd):
        self.layers.received.append(cmd)
        reply = self.layer.run(cmd)
        self.layers.replies = getattr(self.layers, "replies", []) + [reply]
        return reply


class SpecBodies(FakeLayers):
    """The conformance fakes, with the context fake handing out the context spec's agent_task bodies."""

    def __init__(self, scenario):
        super().__init__(scenario)
        real_completed = self.context._completed

        def completed(run_id, case_id, round_no):
            reply = real_completed(run_id, case_id, round_no)
            bodies = [m.AgentTask.model_validate(BODIES[t.task_id]) for t in reply.agent_tasks]
            self.bodies.update({b.task_id: b for b in bodies})
            return reply.model_copy(update={"agent_tasks": bodies})

        self.context._completed = completed


def with_real_agents(layer, scenario="approve_round1"):
    layers = SpecBodies(load_scenario(scenario) if isinstance(scenario, str) else scenario)
    layers.agents = Recorded(layer, layers)
    return layers


def drive(pool, layer, scenario="approve_round1"):
    """driver.drive, with the orchestrator asking the identity service for each task's grant (Runner(grants=...))."""
    from reqagent.orchestrator.runner import Runner
    from tests.conftest import TEST_DB

    layers = with_real_agents(layer, scenario)
    sc = layers.scenario
    runner = Runner(layers=layers, pool=pool, db_url=TEST_DB, config=driver.CONFIG, grants=layer.grants)
    driver.OPEN_RUNNERS.append(runner)
    runner.submit(driver.package_event(sc, sc.packages[0]))
    while (pending := runner.pending(sc.case_id)) and pending["kind"] == "review":
        runner.resume_with(sc.case_id, layers.review_decision(pending["round"], pending["review_id"], pending["run_id"]))
    return sc, layers, runner


def flow(pool, layers, runner) -> dict:
    return {"commands": sorted(type(c).__name__ for c in layers.received),
            "case": rec.transitions(pool, CASE), "run": rec.transitions(pool, ids.run_id(CASE, 1)),
            "events": sorted(e["type"] for e in rec.events_since(pool, CASE, 0)),  # the agents run in parallel: order below
            "tasks": sorted((t["task_id"], t["state"], tuple(t["depends_on"])) for t in rec.tasks_for_case(pool, CASE)),
            "case_state": rec.get_case(pool, CASE)["state"], "pending": runner.pending(CASE)}


def test_port_contract_on_real_s3(world):
    """The master's agent.run example, with the context spec's T4 body, answered by the real layer: a valid agent.completed."""
    clock = Clock(datetime(2026, 10, 15, 9, 16, 41, tzinfo=timezone.utc))  # the example's own time: its deadline is 09:21:41
    layer = world(clock=clock)
    assert isinstance(layer, ports.AgentsPort)

    class Granted:  # the orchestrator asks the identity service for the task's grant before it sends agent.run
        def run(self, cmd):
            return layer.run(cmd.model_copy(update={"access_grant": layer.grants(cmd.case_id, cmd.task_id, cmd.agent)}))

    layers = FakeLayers(load_scenario("approve_round1"))
    layers.agents = Granted()
    contract.check_all(layers, case_id=CASE, trace_id="tr-4f1c2a9e")
    cmd = contract.sample_commands(CASE)[("agents", "run")]
    reply = Granted().run(cmd)
    assert isinstance(reply, m.AgentCompleted) and reply.status == "answered", reply
    assert m.AgentCompleted.model_validate(reply.model_dump()) == reply
    assert reply.reply_schema == cmd.agent_task.reply_schema and reply.result_key == ids.result_key(CASE, T4)
    doc = VerdictsResult.model_validate(json.loads(layer.services.objects.get(reply.result_key)))
    want = _ex("6.2 Live System Verifier (`live_system_verifier`)", 1)  # read at the example's own time, so the same keys
    fields = {"answer", "verdicts", "sources", "policy_results"}
    want["answer"]["read_at"] = want["sources"][0]["retrieved_at"] = want["sources"][1]["retrieved_at"] = "2026-10-15T09:16:41Z"
    want["answer"]["snapshot_key"] = ids.snapshot_key(CASE, f"{T4}/DLP-482", clock.at)  # snapshots are kept per task
    assert doc.model_dump(mode="json", include=fields) == VerdictsResult.model_validate(want).model_dump(mode="json", include=fields)
    refused = layer.run(cmd)  # the example's own grant ID was never issued: refused before any work
    assert refused.status == "failed" and refused.reason == "internal_error"


def test_g1_still_passes_with_real_s3(pg, world):
    """The same flow as with the fake agents: commands, transitions, events and task states."""
    _, fake_layers, fake_runner = driver.drive(pg, "approve_round1", SpecBodies(load_scenario("approve_round1")))
    fake = flow(pg, fake_layers, fake_runner)
    clean(pg)
    _, layers, runner = drive(pg, world())
    real = flow(pg, layers, runner)
    assert real == fake and real["case_state"] == "done" and real["pending"] is None
    runs = [c.task_id for c in driver.sent(layers, m.AgentRun)]
    assert runs.index(T7B) > runs.index(T7) and runs[-1] == T7B  # DLP-517 waits for the research answer
    order = [e["type"] for e in rec.events_since(pg, CASE, 0)]
    assert order[:3] == ["package.ingested", "context.run", "context.completed"]
    assert order.index("consolidation.run") > max(i for i, t in enumerate(order) if t == "agent.completed")


def test_real_agents_settle_each_scenario_task(pg, world):
    """T4 answered from the mock DLP-482; T9 not_found with no past data; T7-n1 researched; T7-n2 after it; the case reaches
    the review with the agents' real answers."""
    layer = world()
    _, layers, runner = drive(pg, layer)
    states = {t["task_id"]: t["state"] for t in rec.tasks_for_case(pg, CASE)}
    assert states == {T4: "answered", T7: "answered", T7B: "answered", T9: "not_found"}
    [consolidation] = driver.sent(layers, m.ConsolidationRun)
    assert {t.task_id: str(t.status) for t in consolidation.tasks} == states and consolidation.failed_tasks == []
    assert driver.sent(layers, m.ReviewRequest), "the case reached the review"
    docs = {t: json.loads(layer.services.objects.get(ids.result_key(CASE, t))) for t in states}
    t4 = VerdictsResult.model_validate(docs[T4])
    assert t4.answer.summary_verdict == "consistent" and t4.answer.record_summary.status == "In progress"
    assert {v.part_id: v.verdict for v in t4.verdicts} == {"part_a91f03be_e1_0014": "supports", "part_77ad31f0_e1_0094": "supports",
                                                          "part_4be1c09d_e1_0048": "does_not_address"}
    t9 = VerdictsResult.model_validate(docs[T9])
    assert t9.answer.summary_verdict == "no_record" and [s.repeats for s in t9.steps if s.step_id == "S2"] == [2]
    assert t9.usage.tool_calls == {"past_data.search": 3, "case.search": 1} and t9.usage.loops == 2
    t7 = TermMeaningResult.model_validate(docs[T7])
    assert t7.answer.meaning.startswith("A plugin") and {s.kind for s in t7.sources} == {"public_page"}
    fetch = next(e for e in t7.search_record.searches if e.tool == "public_sources.fetch")
    assert (fetch.pages, fetch.dropped_by_page_check) == (2, 1)  # the injected fixture page was dropped
    t7b = VerdictsResult.model_validate(docs[T7B])
    assert t7b.answer.entity_id == "DLP-517" and t7b.answer.record_summary.status == "Open"
    assert sum(r.usage.llm_calls for r in layers.replies) == 5 and all(r.usage.tool_calls for r in layers.replies)
    with pg.connection() as conn:
        components = {r[0] for r in conn.execute("SELECT DISTINCT component FROM app.step_io WHERE case_id = %s", (CASE,))}
    assert {"agent.live_system_verifier.task_intake", "live_system.connector", "retrieval.merge", "web_research.page_check",
            "model_step.output_validator", "agent.precedent.reply_check"} <= components


def test_failure_scenarios_on_real_agents(pg, world):
    """The ticket system is down: the live tasks fail with tool_unavailable after the orchestrator's retries; the rest settle
    and the case still goes to consolidation with the failures listed."""
    connectors = copy.deepcopy(CONFIG.connectors)
    connectors["ticket_system"]["command"] = ["python", "mock_servers/no_such_server.py"]
    layer = world(connectors=connectors)
    _, layers, runner = drive(pg, layer)
    states = {t["task_id"]: t["state"] for t in rec.tasks_for_case(pg, CASE)}
    assert states[T4] == "failed" and states[T9] == "not_found" and states[T7] == "answered"
    failures = [f for f in rec.failures(pg, CASE) if f["task_id"] == T4]
    assert len(failures) == CONFIG.limits.task.attempts and {f["reason_code"] for f in failures} == {"tool_unavailable"}
    [consolidation] = driver.sent(layers, m.ConsolidationRun)
    assert {f.task_id: str(f.reason) for f in consolidation.failed_tasks}[T4] == "tool_unavailable"
    attempts = [c.attempt for c in driver.sent(layers, m.AgentRun) if c.task_id == T4]
    assert attempts == [1, 2, 3]
    assert len({c.access_grant for c in driver.sent(layers, m.AgentRun) if c.task_id == T4}) == 3  # a new grant per retry

