"""The per-step mock answers (src/reqagent/gateways/mock_steps), through the real gateway in mock mode: DSPy parses each
mock's JSON into the step's typed outputs, then every layer's own checks run. Each step must pass them on the first call
(no invalid_reply, no repair); each layer's stitch path must reach the review; and a broken mock must be caught."""
import copy
import json
from datetime import datetime, timezone

import pytest

from reqagent.agents import evals
from reqagent.agents.definitions import golden_items, load_definition
from reqagent.agents.live_verifier import LiveSystemVerifierAgent
from reqagent.agents.policy import PolicyAgent
from reqagent.agents.precedent import PrecedentAgent
from reqagent.agents.research import ExternalResearchAgent
from reqagent.consolidation import critics
from reqagent.consolidation import layer as lay
from reqagent.consolidation.rationale_checks import check_round
from reqagent.consolidation.requirement_drafter import draft_round
from reqagent.context import prepare
from reqagent.context.extract_items import StepFailed, extract_window
from reqagent.context.organise_topics import organise
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.core.settings import Settings
from reqagent.gateways import mock_model
from reqagent.gateways.model_gateway import ModelGateway
from reqagent.stores import records as rec
from tests.agents.contract import WORLD
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import load_scenario
from tests.consolidation import fixtures as cfx
from tests.context import fixtures as fx
from tests.orchestrator import driver

CONFIG = driver.CONFIG
CASE = fx.CASE


@pytest.fixture
def gateway(tmp_path):
    return ModelGateway(CONFIG.models, Settings(_env_file=None, mock_model=True), recordings=tmp_path)


def calls(gw: ModelGateway, step: str) -> int:
    return gw.usage.get(step, {}).get("calls", 0)


def break_mock(monkeypatch, step: str, change):
    """Wraps a step's mock so its answer is changed before DSPy parses it."""
    real = mock_model.MOCKS[step]

    def broken(inputs):
        out = copy.deepcopy(real(inputs))
        change(out)
        return out
    monkeypatch.setitem(mock_model.MOCKS, step, broken)


# --- context: extract_items and organise_topics -------------------------------------------------------------------
def extract_all(gw):
    parts, brief = fx.stored_parts(), fx.brief()
    plan = prepare.prepare(CASE, list(parts.values()), brief, CONFIG)
    outs = []
    for w in plan.windows:
        seen = set(w.part_ids) | set(w.context_part_ids or [])
        outs.append(extract_window(w, signals=[x for x in plan.signals if x.part_id in seen], parts=parts, brief=brief, config=CONFIG,
                                   gateway=gw, case_id=CASE, run_id="run-1"))
    return plan, outs


def test_extract_items_passes_every_check_first_time(gateway):
    plan, outs = extract_all(gateway)
    assert len(plan.windows) == 3 and calls(gateway, "extract_items") == 3  # one call per window: no repair
    for out in outs:
        assert out.calls == 1 and out.dropped == [] and out.changed == []
    items = {i.item_id: i for o in outs for i in o.items}
    assert {i.need for i in items.values()} == {None, "system_state", "prior_decision", "unknown_term", "confirmation"}
    parts = fx.stored_parts()
    for i in items.values():  # quoted word for word from its own part
        assert " ".join(i.quote.split()) in " ".join(parts[i.part_ids[0]].text.split())


def test_organise_topics_passes_every_check_first_time(gateway):
    _, outs = extract_all(gateway)
    items = [i for o in outs for i in o.items]
    org = organise(items, seeded=[], case_items=[], parts=fx.stored_parts(), brief=fx.brief(), config=CONFIG, gateway=gateway,
                   case_id=CASE, run_id="run-1")
    assert org.calls == 1 and org.fixed == [] and calls(gateway, "organise_topics") == 1
    placed = [x.item_id for t in org.topics for x in t.members]
    assert sorted(placed) == sorted(i.item_id for i in items)  # every item in exactly one topic
    dlp482 = next(t for t in org.topics if any(n.inputs == {"entity_id": "DLP-482"} for n in t.needs))
    assert len(dlp482.conflicts) == 1 and "Mock rule" in dlp482.conflicts[0].note  # PRD vs Slack, by the polarity rule


# --- agents: the five model steps, through the real shell with replayed tools --------------------------------------
AGENTS = [(LiveSystemVerifierAgent, "live_system_verifier", 0, "answered"), (PrecedentAgent, "precedent", 0, "not_found"),
          (PrecedentAgent, "precedent", 1, "answered"), (ExternalResearchAgent, "external_research", 0, "answered"),
          (PolicyAgent, "policy", 0, "answered")]


def run_agent(cls, agent_id, n, gw, monkeypatch):
    """The eval harness's replay run (tools answered from the golden item), with the mock-mode gateway as the model."""
    it = golden_items(load_definition(agent_id).evals.golden_set)[n].model_copy(deep=True)
    for c in it.recorded_calls:
        if c.call == "public_sources.search":
            c.input = {}  # the recorded queries were the scripted model's; the mock plans its own
    monkeypatch.setattr(evals, "RecordedModel", lambda answers: gw)
    return evals.run_item(cls, load_definition(agent_id), it, **WORLD)


@pytest.mark.parametrize("cls,agent_id,n,status", AGENTS, ids=[f"{a}-{n}" for _, a, n, _ in AGENTS])
def test_agent_model_steps_pass_every_check_first_time(cls, agent_id, n, status, gateway, monkeypatch):
    reply, doc, services = run_agent(cls, agent_id, n, gateway, monkeypatch)
    rows = services.record_step_rows
    assert reply.status == status and doc is not None, reply
    assert [r for r in rows if r["component"] == "model_step.repair"] == []
    assert [r["status"] for r in rows if r["component"].endswith(".reply_check")] in ([], ["ok"])  # the reply check passed once
    validated = [r["output"] for r in rows if r["component"] == "model_step.output_validator"]
    assert all(v["valid"] for v in validated) and len(validated) == reply.usage.llm_calls == sum(gateway.usage[s]["calls"] for s in gateway.usage)


def test_agent_answers_follow_the_rules(gateway, monkeypatch):
    _, live, _ = run_agent(LiveSystemVerifierAgent, "live_system_verifier", 0, gateway, monkeypatch)
    assert {v["part_id"]: v["verdict"] for v in live["verdicts"]} == {
        "part_a91f03be_e1_0014": "supports", "part_77ad31f0_e1_0094": "supports", "part_4be1c09d_e1_0048": "does_not_address"}
    _, past, _ = run_agent(PrecedentAgent, "precedent", 1, gateway, monkeypatch)
    assert past["answer"]["summary_verdict"] == "confirmed" and past["sources"][0]["source_id"] == "pd-RC-2026-0098-DEC-03"
    _, research, _ = run_agent(ExternalResearchAgent, "external_research", 0, gateway, monkeypatch)
    assert research["answer"]["meaning"].startswith("The plugin") and research["sources"][0]["kind"] == "public_page"
    _, policy, _ = run_agent(PolicyAgent, "policy", 0, gateway, monkeypatch)
    assert {(r["req_id"], r["policy_id"]): r["result"] for r in policy["results"] if r["checked_by"] == "agent"} == {
        ("FR-04", "POL-SEC-017"): "matches_policy", ("FR-07", "POL-SEC-017"): "does_not_match_policy"}  # "not blocked"
    assert all(r["reason"].startswith("Mock model rule:") for r in policy["results"] if r["checked_by"] == "agent")


# --- consolidation: drafter, rationale checks, critics ---------------------------------------------------------------
def test_the_gateway_keeps_the_rationale_alias(gateway):
    """A rationale step's `from` must come back as `from`, not `from_` (the gateway dumps outputs by alias)."""
    intake, src = cfx.round1_sources()
    drafted = draft_round(intake, src, config=cfx.config(), gateway=gateway, objects=cfx.MemoryObjects(), run_id="run-1")
    assert drafted.not_drafted == []


def test_drafter_rationale_and_critics_pass_every_check_first_time(gateway):
    intake, src = cfx.round1_sources()
    drafted = draft_round(intake, src, config=cfx.config(), gateway=gateway, objects=cfx.MemoryObjects(), run_id="run-1")
    topics = [t.topic_id for t in intake.topics if t.task_results]
    assert drafted.not_drafted == [] and drafted.calls == len(topics) == calls(gateway, "draft_requirements")
    checked = check_round(drafted.outputs, intake, src, policies=cfx.POLICIES,
                          redraft=lambda t, e: pytest.fail(f"rebuild asked for {t}: {e}"))
    assert checked.result.rebuilt == [] and checked.result.unverified == [] and checked.dropped_topics == []
    assert all(c.passed for c in checked.result.checked) and len(checked.requirements) == len(topics)
    report, n, rules_only = critics.critique(checked.requirements, intake, gateway=gateway, config=cfx.config(),
                                             objects=cfx.MemoryObjects(), run_id="run-1")
    assert n == 1 and rules_only == [] and report.reasoning is not None


def test_critic_flags_vague_terms_as_ambiguity(gateway):
    intake, src = cfx.round1_sources()
    drafted = draft_round(intake, src, config=cfx.config(), gateway=gateway, objects=cfx.MemoryObjects(), run_id="run-1")
    vague = drafted.requirements[0].model_copy(update={"statement": "Block uploads fast."})
    report, n, _ = critics.critique([vague], intake, gateway=gateway, config=cfx.config(), objects=cfx.MemoryObjects(), run_id="run-1")
    assert n == 1 and [(f.check, f.req_id) for f in report.model_findings] == [("ambiguity", vague.req_id)]
    assert '"fast"' in report.model_findings[0].note


# --- stitch paths in mock mode ---------------------------------------------------------------------------------------
def test_stitch_s2_context_in_mock_mode(pg, gateway):
    from reqagent.context.layer import ContextLayer
    from tests.conformance.test_stitch_s2 import POLICIES, Recorded
    from tests.context.fakes import FakeEmbedder, MemoryObjects

    outputs = {ids.output_key(CASE, k, 1, "json"): fx.review_objects()[ids.output_key(CASE, k, 3, "json")] for k in ("brd", "erd")}
    layer = ContextLayer(pool=pg, objects=MemoryObjects(fx.package_objects() | fx.review_objects() | outputs), config=CONFIG,
                         policies=POLICIES, gateway=gateway, embedder=FakeEmbedder())
    layers = FakeLayers(load_scenario("approve_round1"))
    layers.context = Recorded(layer, layers)
    _, layers, runner = driver.drive(pg, "approve_round1", layers)
    assert calls(gateway, "extract_items") == 3 and calls(gateway, "organise_topics") == 1  # one call per window, no repair
    tasks = rec.tasks_for_case(pg, CASE)
    assert {t["agent"] for t in tasks} >= {"live_system_verifier", "precedent", "external_research"}
    assert driver.sent(layers, m.ReviewRequest) and rec.get_case(pg, CASE)["state"] == "done" and runner.pending(CASE) is None
    assert driver.sent(layers, m.ConsolidationRun)[0].open_questions  # the either/or question went to the reviewer


@pytest.mark.docker
def test_stitch_s3_agents_in_mock_mode(pg, tmp_path, gateway):
    from reqagent.agents.layer import AgentsLayer, build_services
    from reqagent.guardrails.service import Guardrails
    from tests.capabilities.fakes import CONFIG as AGENT_CONFIG
    from tests.capabilities.fakes import FACTS, POLICIES, FakeIndex
    from tests.capabilities.web_fixture import fixture_site
    from tests.conformance import test_stitch_s3 as s3

    s3._clear_case_objects()
    rows = [{"case_id": CASE, "part_id": p, "source": "call_globex_2026-10-14.mp3", "kind": "audio_clip", "text": t}
            for p, t in s3.CASE_PARTS.items()]
    with fixture_site(tmp_path) as (_, web):
        services = build_services(pg, AGENT_CONFIG, policies=POLICIES, model=gateway, guardrails=Guardrails(None, config=AGENT_CONFIG),
                                  indexes={"case": FakeIndex(rows, "part_id"), "past_data": FakeIndex([], "record_id")},
                                  case_facts=lambda case_id: FACTS, web=web, clock=lambda: datetime.now(timezone.utc))
        try:
            _, layers, runner = s3.drive(pg, AgentsLayer(services))
        finally:
            services.tools.close()
    states = {t["task_id"]: t["state"] for t in rec.tasks_for_case(pg, CASE)}
    assert states == {s3.T4: "answered", s3.T7: "answered", s3.T7B: "answered", s3.T9: "not_found"}
    assert [r.status for r in layers.replies if r.status == "failed"] == []
    assert driver.sent(layers, m.ReviewRequest) and rec.get_case(pg, CASE)["state"] == "done"
    llm = {step: calls(gateway, step) for step in gateway.usage}
    # one call per model step: T9's candidates are case parts, not past records, so the mock finds no match (not_found)
    assert llm == {"live_statement_check": 2, "precedent_match": 1, "research_query_plan": 1, "research_draft": 1}
    assert sum(r.usage.llm_calls for r in layers.replies) == sum(llm.values())  # no repair call anywhere


def test_stitch_s4_consolidation_in_mock_mode(pg, gateway):
    from reqagent.guardrails.service import Guardrails
    from tests.conformance.test_stitch_s4 import with_real_consolidation
    from tests.consolidation.test_layer import World

    world = World(pg)
    world.gateway = gateway
    world.layer = lay.ConsolidationLayer(pool=pg, objects=world.objects, config=cfx.config(), policies=cfx.POLICIES, gateway=gateway,
                                         check_policies=world.policy, check_output=Guardrails(None, config=cfx.config()).check_output,
                                         embedder=cfx.Embedder())
    _, layers, runner = driver.drive(pg, "approve_round1", with_real_consolidation(world, "approve_round1"))
    done = [c for c in layers.received if isinstance(c, m.ConsolidationRun)]
    assert done and driver.sent(layers, m.ReviewRequest) and rec.get_case(pg, CASE)["state"] == "done"
    pack = world.objects.json(ids.review_pack_key(CASE, 1))
    draft = world.objects.json(ids.draft_requirements_key(CASE, 1))
    assert [r["req_id"] for r in draft["requirements"]] == ["FR-04", "FR-07", "FR-09"]  # one per topic with results
    assert all(r["rationale"] for r in draft["requirements"]) and pack
    assert calls(gateway, "draft_requirements") == 3 + 3 and calls(gateway, "critique_requirements") == 1  # drafts + fix pass


# --- mutation check: a broken mock is caught by the layer's own check, and passes again once restored ----------------
def test_a_misquote_is_dropped_by_the_quote_check(gateway):
    with pytest.MonkeyPatch.context() as mp:
        break_mock(mp, "extract_items", lambda out: out["items"] and out["items"][0].update(quote="Words the part never said."))
        _, outs = extract_all(gateway)
        assert {d["check"] for o in outs for d in o.dropped} == {"quote"}
    _, outs = extract_all(gateway)
    assert all(o.dropped == [] for o in outs)


def test_a_missing_part_fails_the_coverage_check(gateway):
    with pytest.MonkeyPatch.context() as mp:
        break_mock(mp, "extract_items", lambda out: out["part_results"].pop())
        with pytest.raises(StepFailed) as e:
            extract_all(gateway)
        assert e.value.reason == ReasonCode.invalid_reply and "coverage" in e.value.detail
        assert calls(gateway, "extract_items") == 2  # the first call and its one repair
    _, outs = extract_all(gateway)
    assert all(o.calls == 1 for o in outs)


def test_a_requirement_without_rationale_is_not_drafted(gateway):
    intake, src = cfx.round1_sources()
    with pytest.MonkeyPatch.context() as mp:
        break_mock(mp, "draft_requirements", lambda out: [r.update(rationale=[]) for r in out["requirements"]])
        drafted = draft_round(intake, src, config=cfx.config(), gateway=gateway, objects=cfx.MemoryObjects(), run_id="run-1")
        assert drafted.requirements == [] and drafted.not_drafted == ["T4", "T7", "T9"] and drafted.calls == 6  # each repaired once
    drafted = draft_round(intake, src, config=cfx.config(), gateway=gateway, objects=cfx.MemoryObjects(), run_id="run-1")
    assert drafted.not_drafted == [] and drafted.calls == 3


def test_the_mock_answers_are_what_the_gateway_recorded(gateway, tmp_path):
    """The recording holds the parsed, typed outputs: what a replay run (and a later Gemini run) is compared against."""
    extract_all(gateway)
    [one, *_] = sorted((tmp_path / "extract_items").glob("*.json"))
    assert set(json.loads(one.read_text())["outputs"]) == {"reasoning", "part_results", "items"}
