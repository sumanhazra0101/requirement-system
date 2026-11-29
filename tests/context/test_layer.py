"""The context layer as a whole: run, resume, failures, spans, step records, the organise lock (plan Task 7.9)."""
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.config.loader import load_config, load_policies
from reqagent.context import layer as ctx
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.core.schema_registry import spec_examples
from reqagent.gateways.model_gateway import ModelCallFailed
from reqagent.observability import tracing
from reqagent.stores import records
from tests.context import fixtures as fx
from tests.context.fakes import FakeEmbedder, MemoryObjects, ScriptedGateway
from tests.orchestrator.crash import ProcessKilled

ROOT = fx.__file__.rsplit("/tests/", 1)[0]
CONFIG, POLICIES = load_config(ROOT + "/config"), load_policies(ROOT + "/policies")
ARCH_DISPATCH = next(e.data for e in spec_examples(["architecture-overview.md"]) if e.data.get("event") == "context.completed")["dispatch"]


def make(pg, script=None, objects=None):
    gw = ScriptedGateway(script or fx.brain_script())
    return ctx.ContextLayer(pool=pg, objects=objects or MemoryObjects(fx.package_objects()), config=CONFIG, policies=POLICIES,
                            gateway=gw, embedder=FakeEmbedder()), gw


@pytest.fixture
def spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    yield exporter
    exporter.clear()


@pytest.mark.spec("architecture-overview.md §4.2 step 3")
def test_first_run_matches_the_master_example(pg):
    layer, _ = make(pg)
    reply = layer.run(fx.context_run())
    assert isinstance(reply, m.ContextCompleted) and (reply.run_id, reply.case_id) == ("run-RC-2026-0142-01", fx.CASE)
    assert reply.dispatch.model_dump() == ARCH_DISPATCH  # the master's own context.completed, field for field
    assert [b.task_id for b in reply.agent_tasks] == [t.task_id for t in reply.dispatch.tasks]
    assert layer.agent_task(fx.CASE, "task-RC-2026-0142-live-0002") == reply.agent_tasks[2]
    assert layer.working.get_window_plan("run-RC-2026-0142-01") is None  # working memory cleared at the end of the run
    assert [t.topic_id for t in layer.memory.get_topics(fx.CASE)] == ["T11", "T4", "T7", "T9"]
    assert len(layer.memory.get_items(fx.CASE)) == 9


@pytest.mark.spec("D2")
def test_context_completed_ids_only(pg):
    reply = make(pg)[0].run(fx.context_run())
    assert reply.dispatch.open_question_ids == ["T11-n1"]
    assert "contractors" not in reply.dispatch.model_dump_json()  # the question itself stays in case memory


def test_a_finished_run_returns_the_same_dispatch(pg):
    layer, gw = make(pg)
    first = layer.run(fx.context_run())
    again = layer.run(fx.context_run(attempt=2))
    assert again == first and len(gw.calls) == 4  # three windows and one organise call, not repeated


@pytest.mark.spec("context-layer-spec.md L0")
def test_crash_resumes_from_the_last_finished_window(pg):
    script = fx.brain_script() | {"w02": [ProcessKilled(), lambda _: fx.extract_answer("w02")]}
    layer, gw = make(pg, script)
    with pytest.raises(ProcessKilled):
        layer.run(fx.context_run())
    assert layer.working.done_windows("run-RC-2026-0142-01") == {"w01"}
    assert layer.working.get_progress("run-RC-2026-0142-01").stage == "pass_1"
    reply = layer.run(fx.context_run(attempt=2))
    assert isinstance(reply, m.ContextCompleted) and reply.dispatch.model_dump() == ARCH_DISPATCH
    assert gw.keys() == ["w01", "w02", "w02", "w03", "organise_topics"]  # w01 was not read again


@pytest.mark.spec("GAP-007")
def test_failure_emits_context_failed_with_checkpoint(pg):
    bad = fx.extract_answer("w02") | {"part_results": []}
    layer, gw = make(pg, fx.brain_script() | {"w02": [bad, bad]})
    reply = layer.run(fx.context_run())
    assert isinstance(reply, m.ContextFailed) and reply.reason == ReasonCode.invalid_reply and "coverage" in reply.detail
    assert reply.checkpoint.model_dump() == {"key": "working_memory/run-RC-2026-0142-01", "after_step": "extract_items:w01",
                                             "next_step": "extract_items:w02"}
    failed = [r for r in records.steps_for_case(pg, fx.CASE) if r["status"] == "failed"]
    assert [r["component"] for r in failed] == ["context.extract_items"]
    resumed = make(pg, fx.brain_script())[0].run(fx.context_run(attempt=2))  # a retry resumes at the failed window
    assert isinstance(resumed, m.ContextCompleted)


def test_model_failure_is_context_failed(pg):
    layer, _ = make(pg, fx.brain_script() | {"organise_topics": ModelCallFailed(ReasonCode.tool_unavailable, "rate-limited")})
    reply = layer.run(fx.context_run())
    assert (reply.reason, reply.checkpoint.after_step, reply.checkpoint.next_step) == (
        ReasonCode.tool_unavailable, "extract_items:w03", "organise_topics")


def test_missing_manifest_is_an_internal_error(pg):
    reply = make(pg, objects=MemoryObjects())[0].run(fx.context_run())
    assert isinstance(reply, m.ContextFailed) and reply.reason == ReasonCode.internal_error
    assert (reply.checkpoint.after_step, reply.checkpoint.next_step) == ("start", "case_loader")


def test_spans_and_step_records_for_each_box(pg, spans):
    make(pg)[0].run(fx.context_run())
    names = [s.name for s in spans.get_finished_spans() if s.name.startswith("context.")]
    assert names == ["context.case_loader", "context.warm_up", "context.prepare", "context.extract_items", "context.extract_items",
                     "context.extract_items", "context.organise_topics", "context.task_builder"]
    assert all(s.attributes["case_id"] == fx.CASE and s.attributes["status"] == "ok" for s in spans.get_finished_spans()
               if s.name.startswith("context."))
    steps = records.steps_for_case(pg, fx.CASE)
    assert [r["component"] for r in steps] == names
    organise = next(r for r in steps if r["component"] == "context.organise_topics")
    assert organise["reasoning"]["T4"][0]["refs"] and organise["checks"]["fixed"] == []


@pytest.mark.spec("D8")
def test_lock_held_during_organise_topics_and_task_builder(pg):
    held = []

    def probe(_):
        with pg.connection() as conn:
            got = conn.execute("SELECT pg_try_advisory_lock(hashtext(%s))", (f"organise:{fx.CASE}",)).fetchone()[0]
            if got:
                conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (f"organise:{fx.CASE}",))
        held.append(not got)
        return fx.organise_answer()

    make(pg, fx.brain_script() | {"organise_topics": probe})[0].run(fx.context_run())
    with pg.connection() as conn:
        free = conn.execute("SELECT pg_try_advisory_lock(hashtext(%s))", (f"organise:{fx.CASE}",)).fetchone()[0]
        conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (f"organise:{fx.CASE}",))
    assert held == [True] and free


@pytest.mark.parametrize("policy", ["local_only", "none"])
def test_local_only_package_never_reaches_the_gateway(pg, policy):
    layer, gw = make(pg, objects=MemoryObjects(fx.package_objects(policy)))
    reply = layer.run(fx.context_run())
    assert gw.calls == [] and isinstance(reply, m.ContextCompleted) and reply.dispatch.tasks == []
    assert len(layer.memory.get_parts(fx.CASE)) == 12  # stored and shown, not analysed


def test_context_identity_cannot_write_configuration():
    assert "config_maintainer" not in ctx.SERVICE_IDENTITY["roles"] and ctx.SERVICE_IDENTITY["id"] == "svc:context"
    with pytest.raises(Exception):
        CONFIG.playbook.settings.window_max_parts = 1  # configuration is read-only to the layer


def test_whole_run_through_dspy_recorded_then_replayed_with_zero_calls(pg, tmp_path):
    """The real model gateway and DSPy signatures, with DummyLM: a recorded run replays on an empty database with every
    model forbidden, and gives the same dispatch."""
    from dspy.utils import DummyLM

    from reqagent.core.settings import Settings
    from reqagent.gateways.model_gateway import ModelGateway
    from tests.conftest import clean
    from tests.gateways.test_model_gateway import Forbidden

    settings = Settings(_env_file=None)
    answers = {"part_4be1c09d_e1_0047": fx.extract_answer("w01"), "part_a91f03be_e1_0014": fx.extract_answer("w02"),
               "part_77ad31f0_e1_0094": fx.extract_answer("w03"), "w01-i06": fx.organise_answer()}
    # the model is asked for `evidence_trail` (gateways/evidence_trail.py); the fixtures write it as `reasoning`
    answers = {k: {("evidence_trail" if f == "reasoning" else f): v for f, v in a.items()} for k, a in answers.items()}
    live = ModelGateway(CONFIG.models, settings, recordings=tmp_path, make_lm={settings.llm_primary: DummyLM(answers),
                                                                              settings.llm_strong: DummyLM(answers)}.get)

    def layer(gw):
        return ctx.ContextLayer(pool=pg, objects=MemoryObjects(fx.package_objects()), config=CONFIG, policies=POLICIES, gateway=gw,
                                embedder=FakeEmbedder())

    recorded = layer(live).run(fx.context_run())
    assert recorded.dispatch.model_dump() == ARCH_DISPATCH and live.usage["extract_items"]["calls"] == 3
    clean(pg)
    forbidden = {m_: Forbidden() for m_ in (settings.llm_primary, settings.llm_strong, settings.llm_fallback, settings.llm_offline)}
    replay = ModelGateway(CONFIG.models, settings, recordings=tmp_path, replay=True, make_lm=forbidden.get)
    assert layer(replay).run(fx.context_run()) == recorded
    assert replay.usage == {"extract_items": {"calls": 0, "replayed": 3, "tokens_in": 0, "tokens_out": 0},
                            "organise_topics": {"calls": 0, "replayed": 1, "tokens_in": 0, "tokens_out": 0}}


def test_item_ids_stay_unique_across_windows(pg):
    """The Slack window answers with an item ID the PRD window already used: both items are kept, under distinct IDs."""
    import json

    slack = json.loads(json.dumps(fx.extract_answer("w03")).replace("w11-i02", "w08-i03"))
    organise = json.loads(json.dumps(fx.organise_answer()).replace("w11-i02", "w08-i03-2"))
    layer, _ = make(pg, fx.brain_script() | {"w03": lambda _: slack, "organise_topics": lambda _: organise})
    reply = layer.run(fx.context_run())
    assert isinstance(reply, m.ContextCompleted) and reply.dispatch.model_dump() == ARCH_DISPATCH
    items = {i.item_id: i for i in layer.memory.get_items(fx.CASE)}
    assert len(items) == 9 and items["w08-i03"].part_ids == ["part_a91f03be_e1_0014"]
    assert items["w08-i03-2"].part_ids == ["part_77ad31f0_e1_0094"]


LATER = "RC-2026-0150"


def later_case(pg):
    """A second case for the same account: past data holds an approved requirement, a question left open and an approved
    term from RC-2026-0098."""
    from datetime import datetime, timezone

    from reqagent.context import schemas as s
    from reqagent.stores.past_data import PastData

    pd = PastData(pg, FakeEmbedder())
    keys = dict(case_id="RC-2026-0098", review_id="rev-RC-2026-0098-r1", account_id="crm-acc-00731", product_area="GenAI DLP",
                approved_at=datetime(2026, 7, 1, tzinfo=timezone.utc), participant_ids=["pt_51c0e9"])
    pd.add_requirement(s.PastRequirement(record_id="RC-2026-0098:FR-01", req_id="FR-01", statement="Log uploads from internal tools.",
                                         source_part_ids=["part_0098_0007"], **keys))
    pd.add_open_question(s.PastOpenQuestion(record_id="RC-2026-0098:T5-n1", question_id="T5-n1", question="Block or warn for interns?",
                                            source_part_ids=["part_0098_0031"], **keys))
    pd.add_term(s.PastTerm(record_id="RC-2026-0098:task-RC-2026-0098-research-0001", term="Copilot Workspace plugin",
                           meaning="A coding assistant plugin.", **keys))

    def organise(inputs):  # the Brain puts a need on the carried-over requirement's member
        answer = fx.organise_answer()
        h1 = next(t for t in inputs["seeded_topics"] if t["label"] == "FR-01")
        rid = h1["members"][0]["item_id"]
        answer["topics"].append(h1 | {"needs": [{"need_id": "H1-n1", "need": "prior_decision", "inputs": {"reference": "FR-01"},
                                                 "from_item": rid}],
                                      "reasoning_steps": [{"n": 9, "thought": "Logging was approved before; blocking is asked now.",
                                                           "refs": [rid]}]})
        return answer

    return make(pg, fx.brain_script() | {"organise_topics": organise}, objects=MemoryObjects(fx.package_objects(case=LATER)))


@pytest.mark.spec("context-layer-spec.md §6.2 later cases; F.4")
def test_later_case_carried_over_topic_raises_a_task(pg):
    layer, gw = later_case(pg)
    reply = layer.run(fx.context_run(run_id=f"run-{LATER}-01", case=LATER))
    assert isinstance(reply, m.ContextCompleted), reply
    assert reply.dispatch.first_run is False
    h1 = next(t for t in reply.dispatch.tasks if t.need_id == "H1-n1")
    assert (h1.topic_id, h1.agent) == ("H1", "precedent")
    record = layer.memory.get_dispatch(LATER, f"run-{LATER}-01")
    assert next(t for t in record.tasks if t.need_id == "H1-n1").triggered_by.model_dump() == {
        "item_id": "RC-2026-0098:FR-01", "part_id": "part_0098_0007", "quote": "Log uploads from internal tools."}
    brief = layer.memory.get_brief(LATER)
    assert brief.known_terms.from_history == ["Copilot Workspace plugin"]
    assert [(t.topic_id, t.label) for t in brief.seeded_topics] == [("H1", "FR-01"), ("H2", "T5-n1")]  # the open question too
    w01 = next(c for c in gw.calls if c["key"] == "w01")["inputs"]["window"]
    plugin = next(p for p in w01["parts"] if p["part_id"] == fx.P + "0101")
    assert not [x for x in plugin["signals"] if x["type"] == "unknown_term"]  # approved before: no longer an unknown term


@pytest.mark.spec("FR.3: a failed step leaves a failed step record")
def test_any_exception_leaves_a_failed_step_record(pg, spans):
    def broken(_):
        raise KeyError("T99")

    layer, _ = make(pg, fx.brain_script() | {"organise_topics": broken})
    reply = layer.run(fx.context_run())
    assert isinstance(reply, m.ContextFailed) and reply.reason == ReasonCode.internal_error and "KeyError" in reply.detail
    failed = [r for r in records.steps_for_case(pg, fx.CASE) if r["status"] == "failed"]
    assert [r["component"] for r in failed] == ["context.organise_topics"] and "KeyError" in failed[0]["checks"]["errors"]
    span = next(s for s in spans.get_finished_spans() if s.name == "context.organise_topics")
    assert span.attributes["status"] == "failed"


@pytest.mark.spec("context-layer-spec.md L0: progress windows.failed")
def test_progress_counts_failed_windows(pg):
    bad = fx.extract_answer("w02") | {"part_results": []}
    layer, _ = make(pg, fx.brain_script() | {"w02": [bad, bad]})
    layer.run(fx.context_run())
    assert layer.working.get_progress("run-RC-2026-0142-01").windows == {"total": 3, "done": 1, "failed": 1}
    make(pg, fx.brain_script())[0].working.put_items("run-RC-2026-0142-01", "w02", [], 0)  # the retry finishes it
    assert layer.working.get_progress("run-RC-2026-0142-01").windows == {"total": 3, "done": 2, "failed": 0}
