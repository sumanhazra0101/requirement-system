"""The consolidation layer as a whole: run, hold and resume, revision round, finalize, failures, spans, identity
(consolidation-layer-spec.md §1, §2, §4-§8, §10-§11; plan Tasks 10.7 and 10.11, D26, D31)."""
import hashlib
import io
import json

import pdfplumber
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pydantic import ValidationError

from reqagent.consolidation import layer as lay
from reqagent.consolidation.render.json_doc import content_hash
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.guardrails.service import Guardrails
from reqagent.observability import tracing
from reqagent.stores.case_memory import CaseMemory
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md §1-§11")
CASE = fx.CASE
BOXES = ["intake", "requirement_drafter", "rationale_checks", "feedback_accounting", "critics", "policy_check", "guardrails_check",
         "document_builder", "provenance", "completion"]


class World:
    def __init__(self, pg, script=None, policy=None):
        self.memory = CaseMemory(pg, fx.Embedder())
        fx.seed_memory(self.memory)
        self.objects = fx.objects()
        self.gateway = fx.ScriptedGateway(script or fx.script())
        self.policy = policy or fx.FakePolicyAgent()
        self.layer = lay.ConsolidationLayer(pool=pg, objects=self.objects, config=fx.config(), policies=fx.POLICIES,
                                            gateway=self.gateway, check_policies=self.policy,
                                            check_output=Guardrails(None, config=fx.config()).check_output, embedder=fx.Embedder())


@pytest.fixture
def world(pg):
    return World(pg)


@pytest.fixture
def spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


def test_completed_fields(world):
    done = world.layer.run(fx.run_command())
    assert isinstance(done, m.ConsolidationCompleted) and not done.final
    want = fx.spec("K11 Completion#1")
    assert (done.run_id, done.case_id, done.open_items, done.provenance_key, done.review_pack_key) == \
        (want["run_id"], want["case_id"], want["open_items"], want["provenance_key"], want["review_pack_key"])
    assert [(o.kind, o.key, o.renditions) for o in done.outputs] == [(o["kind"], o["key"], o["renditions"]) for o in want["outputs"]]
    for o in done.outputs:  # every output carries the hash of the JSON the case store holds (§4.11)
        stored = world.objects.json(o.key)
        assert o.content_sha256 == stored["content_sha256"] == content_hash(stored)
        assert f"sha256:{o.content_sha256}" in world.objects.get(o.renditions["md"]).decode()
        assert world.objects.get(o.renditions["pdf"]).startswith(b"%PDF")
    # usage: the layer's own calls (3 drafts, 2 fix passes: T7 and T9, 1 critic) and the Policy Agent's
    assert done.usage == {"llm_calls": 8, "consolidation": {"llm_calls": 6, "detail": {"draft": 3, "rebuild": 0, "fix": 2, "critic": 1,
                                                                                      "hold_fix": 0}},
                          "policy_agent": {"llm_calls": 2, "tool_calls": {"policy_registry.read": 2}}, "guardrails_calls": 1}
    assert [(f.req_id, f.policy_id, f.mark, f.reason) for f in done.policy_flags] == [("FR-07", "POL-SEC-017", "does_not_match_policy", None)]
    pack = world.objects.json(done.review_pack_key)
    assert [r["req_id"] for r in pack["requirements"]] == ["FR-02", "FR-04", "FR-07", "FR-09"]
    assert world.objects.json(done.provenance_key) == fx.spec("K10 Provenance and review pack#1")
    assert world.objects.json(ids.draft_requirements_key(CASE, 1))["round"] == 1  # D27: what the Policy Agent checked


def test_run_twice_gives_the_same_completion(world):
    first = world.layer.run(fx.run_command())
    calls = len(world.gateway.calls)
    assert world.layer.run(fx.run_command()) == first and len(world.gateway.calls) == calls


def test_missing_result_fails_with_a_checkpoint(world):
    del world.objects.objects[ids.result_key(CASE, "task-RC-2026-0142-past-0001")]
    failed = world.layer.run(fx.run_command())
    assert isinstance(failed, m.ConsolidationFailed) and failed.reason == "internal_error" and failed.round == 1
    assert failed.checkpoint.next_step == "intake"


def test_unavailable_model_or_guardrails_fails(pg):
    from reqagent.gateways.model_gateway import ModelCallFailed

    w = World(pg, script=fx.script() | {"draft_requirements:T7": ModelCallFailed("tool_unavailable", "no provider")})
    failed = w.layer.run(fx.run_command())
    assert (failed.reason, failed.checkpoint.next_step) == ("tool_unavailable", "requirement_drafter")
    w = World(pg)
    w.layer.check_output = lambda texts: (_ for _ in ()).throw(ConnectionError("down"))
    failed = w.layer.run(fx.run_command())
    assert (failed.reason, failed.checkpoint.next_step) == ("tool_unavailable", "guardrails_check")
    assert not w.objects.exists(ids.output_key(CASE, "brd", 1, "json"))  # nothing is released unchecked


def test_policy_agent_failure_continues_with_policy_unchecked(pg):
    w = World(pg, policy=fx.FakePolicyAgent(fail_times=3))
    done = w.layer.run(fx.run_command())
    assert isinstance(done, m.ConsolidationCompleted) and {f.mark for f in done.policy_flags} == {"policy_unchecked"}
    assert w.objects.json(done.review_pack_key)["policy_unchecked"] == ["FR-02", "FR-04", "FR-07", "FR-09"]


def test_spans_per_box(world, spans):
    world.layer.run(fx.run_command())
    names = [s.name for s in spans.get_finished_spans() if s.name.startswith("consolidation.") and not s.name.endswith(".topic")]
    assert [n for n in dict.fromkeys(names)] == [f"consolidation.{b}" for b in BOXES]
    topics = [dict(s.attributes) for s in spans.get_finished_spans() if s.name == "consolidation.requirement_drafter.topic"]
    assert len(topics) == 3 and all(a["case_id"] == CASE and a["status"] == "ok" for a in topics)
    for s in spans.get_finished_spans():
        if s.name.startswith("consolidation."):
            assert not any("block" in str(v).lower() for v in s.attributes.values())  # IDs and counts, never content


def test_consolidation_cannot_write_configuration(world):
    """D26: read-only configuration. The identity has no role that writes configuration, the configuration object can't
    be changed, and a run writes only under the case's own keys."""
    assert lay.SERVICE_IDENTITY["id"] == "svc:consolidation"
    assert not any("config" in r and "writ" in r for r in lay.SERVICE_IDENTITY["roles"])
    with pytest.raises(ValidationError):
        world.layer.config.vague_terms = []
    before = set(world.objects.objects)
    world.layer.run(fx.run_command())
    assert all(k.startswith(f"case/{CASE}/outputs/") or k.startswith(f"case/{CASE}/work/") or k.startswith(f"case/{CASE}/consolidation/")
               for k in set(world.objects.objects) - before)


# --- the Guardrails hold (§4) -----------------------------------------------------------------------------------------
EMAIL = "Ask jane.doe@globex.example for the list of internal tools."


def _with_email(answer_for_t9):
    a = fx.draft_answer("T9")
    a["requirements"][0]["goal"] = EMAIL
    return answer_for_t9 or a


def _hold_world(pg, fixed=None):
    clean = fx.draft_answer("T9")
    return World(pg, script=fx.script() | {"draft_requirements:T9": lambda i: (fixed or clean) if any(
        "Owner's instruction" in e for e in i["draft_input"]["errors"]) else _with_email(None)})


def _resume(held, decision, **kw):
    return m.ConsolidationResume(command="consolidation.resume", case_id=CASE, round=1, hold_id=held.hold_id,
                                 decisions=[m.FindingDecision(finding_id=held.findings[0].finding_id, decision=decision, **kw)])


def test_seeded_personal_data_causes_hold(pg):
    w = _hold_world(pg)
    held = w.layer.run(fx.run_command())
    assert isinstance(held, m.ConsolidationHeld) and held.hold_id == "hold-RC-2026-0142-r1-01"
    [f] = held.findings
    assert (f.class_, f.req_id, f.location["field"]) == ("personal_data", "FR-07", "goal")
    assert "jane.doe" not in held.model_dump_json()
    assert w.objects.exists(f"case/{CASE}/consolidation/round-1/checkpoints/guardrails_check.json")
    assert not w.objects.exists(ids.output_key(CASE, "brd", 1, "json"))  # the rest of the draft waits


def test_allow_continues(pg):
    w = _hold_world(pg)
    held = w.layer.run(fx.run_command())
    done = w.layer.resume(_resume(held, "allow", reason="A shared team address, not a person's."))
    assert isinstance(done, m.ConsolidationCompleted) and done.run_id == "run-RC-2026-0142-01"
    pack = w.objects.json(done.review_pack_key)
    assert pack["allowed_findings"] == [{"finding_id": "gr-r1-01", "class": "personal_data", "req_id": "FR-07",
                                         "reason": "A shared team address, not a person's.", "field": "goal",
                                         "text_sha256": hashlib.sha256(EMAIL.encode()).hexdigest()}]
    assert EMAIL in w.objects.get(ids.output_key(CASE, "brd", 1, "md")).decode()  # the text is kept
    assert done.usage["guardrails_calls"] == 2


def test_fix_rechecked(pg):
    w = _hold_world(pg)
    held = w.layer.run(fx.run_command())
    done = w.layer.resume(_resume(held, "fix", comment="Use the person's token, not the address."))
    assert isinstance(done, m.ConsolidationCompleted)
    fix_call = [c for c in w.gateway.calls if c["key"] == "draft_requirements:T9"][-1]
    assert any("Use the person's token" in e for e in fix_call["inputs"]["draft_input"]["errors"])
    assert EMAIL not in w.objects.get(ids.output_key(CASE, "brd", 1, "md")).decode()
    assert done.usage["consolidation"]["detail"]["hold_fix"] == 1 and done.usage["guardrails_calls"] == 2


def test_finding_back_after_two_fixes_goes_to_review_marked(pg):
    w = _hold_world(pg, fixed=_with_email(None))  # every fix brings the address back
    held = w.layer.run(fx.run_command())
    held2 = w.layer.resume(_resume(held, "fix", comment="Remove the address."))
    assert isinstance(held2, m.ConsolidationHeld) and held2.hold_id == "hold-RC-2026-0142-r1-02"
    done = w.layer.resume(_resume(held2, "fix", comment="Remove the address, please."))
    assert isinstance(done, m.ConsolidationCompleted)
    fr07 = next(r for r in w.objects.json(done.outputs[0].key)["requirements"] if r["req_id"] == "FR-07")
    assert any(x["mark"] == "Guardrails finding" for x in fr07["marks"])


def test_resume_for_another_hold_fails(pg):
    w = _hold_world(pg)
    held = w.layer.run(fx.run_command())
    wrong = _resume(held, "allow", reason="x").model_copy(update={"hold_id": "hold-RC-2026-0142-r1-09"})
    assert isinstance(w.layer.resume(wrong), m.ConsolidationFailed)


def test_time_held_does_not_count_against_the_round_deadline(pg):
    """§8: the round's deadline excludes holds. A hold longer than the whole deadline still resumes; the time left when
    the round was held is what the rest of the round gets."""
    from datetime import datetime, timedelta, timezone

    now = [datetime(2026, 10, 16, 14, 0, tzinfo=timezone.utc)]
    cmd = fx.run_command().model_copy(update={"deadline": now[0] + timedelta(minutes=30)})
    w = _hold_world(pg)
    w.layer.clock = lambda: now[0]
    held = w.layer.run(cmd)
    now[0] += timedelta(hours=5)  # the owner decides five hours later
    done = w.layer.resume(_resume(held, "allow", reason="A shared team address."))
    assert isinstance(done, m.ConsolidationCompleted), done

    w = _hold_world(pg)
    start = datetime(2026, 10, 16, 14, 0, tzinfo=timezone.utc)
    w.layer.clock = lambda: start
    held = w.layer.run(cmd)
    times = iter([start + timedelta(hours=5)])  # resumed five hours later; then the rest of the round takes 31 minutes
    w.layer.clock = lambda: next(times, start + timedelta(hours=5, minutes=31))
    failed = w.layer.resume(_resume(held, "allow", reason="A shared team address."))
    assert isinstance(failed, m.ConsolidationFailed) and failed.reason == "deadline_missed"


# --- a revision round (§5) ---------------------------------------------------------------------------------------------
def test_round_2_redrafts_only_what_feedback_touches(pg):
    answers = fx.round2_answers()
    w = World(pg)
    w.layer.run(fx.run_command())
    w.objects.put(f"case/{CASE}/reviews/rev-{CASE}-r1.json", json.dumps(fx.review_record()).encode())
    w.objects.put(ids.result_key(CASE, fx.LIVE3), json.dumps(fx.live3_doc()).encode())
    w.gateway.script |= {"draft_requirements:T4": answers["T4"], "draft_requirements:T7": answers["T7"],
                         "draft_requirements:T9": answers["T9"],
                         "draft_requirements:T11": fx.answer_amendments()}
    w.layer.check_policies = fx.FakePolicyAgent(mismatch=())
    done = w.layer.run(fx.run_command(2))
    assert isinstance(done, m.ConsolidationCompleted), done
    round2 = [c["key"] for c in w.gateway.calls[-5:]]
    assert round2 == ["draft_requirements:T7", "draft_requirements:T9", "draft_requirements:T11", "draft_requirements:T4",
                      "critique_requirements"]  # T4 after the answer's topic, which amends FR-02 and FR-04
    t4 = w.gateway.calls[-2]["inputs"]["draft_input"]
    assert [d["feedback_id"] for d in t4["decisions"]] == ["fb-r1-01"] and [p["req_id"] for p in t4["previous"]] == ["FR-02", "FR-04"]
    t9 = w.gateway.calls[-4]["inputs"]["draft_input"]
    assert [d["feedback_id"] for d in t9["decisions"]] == ["fb-r1-02"]  # the answer amends nothing of T9
    assert [p["policy_id"] for p in t9["policies"]] == ["POL-SEC-017"]  # §5.2: the policy FR-07 was checked against
    pack = w.objects.json(done.review_pack_key)
    assert [(r["feedback_id"], r["status"]) for r in pack["feedback_resolution"]] == [
        ("fb-r1-01", "addressed"), ("fb-r1-02", "addressed"), ("fb-r1-03", "addressed")]
    changes = pack["changes_since_last_round"]
    assert changes["answered_questions"] == ["T11-n1"] and changes["marks_removed"] == [{"req_id": "FR-07", "mark": "Does not match policy"}]
    assert done.outputs[0].key == ids.output_key(CASE, "brd", 2, "json") and done.open_items == 0
    assert w.objects.json(done.outputs[0].key)["decisions_in_review"][0]["feedback_id"] == "fb-r1-01"


def test_an_answer_redrafts_only_the_topics_it_amends(pg):
    """§5.1: the question's topic is drafted with the answer and the earlier requirements; only the topics whose
    requirements it amends are drafted again (with their own sources), not every topic."""
    w = World(pg)
    w.layer.run(fx.run_command())
    review = fx.review_record() | {"feedback": fx.FB_R1[:1]}
    w.objects.put(f"case/{CASE}/reviews/rev-{CASE}-r1.json", json.dumps(review).encode())
    w.gateway.script |= {"draft_requirements:T4": fx.round2_answers()["T4"], "draft_requirements:T11": fx.answer_amendments()}
    cmd = fx.run_command(2).model_copy(update={"feedback_ids": ["fb-r1-01"], "tasks": [], "reused_task_ids": list(fx.TASKS)})
    before = len(w.gateway.calls)
    done = w.layer.run(cmd)
    assert isinstance(done, m.ConsolidationCompleted), done
    assert w.gateway.steps()[before:] == ["draft_requirements:T11", "draft_requirements:T4", "critique_requirements"]
    t11 = w.gateway.calls[before]["inputs"]["draft_input"]
    assert [p["req_id"] for p in t11["previous"]] == ["FR-02", "FR-04", "FR-07", "FR-09"]
    t4 = w.gateway.calls[before + 1]["inputs"]["draft_input"]
    assert [d["feedback_id"] for d in t4["decisions"]] == ["fb-r1-01"] and [p["req_id"] for p in t4["previous"]] == ["FR-02", "FR-04"]
    brd = w.objects.json(done.outputs[0].key)
    assert [r["req_id"] for r in brd["requirements"]] == ["FR-02", "FR-04", "FR-07", "FR-09"]
    assert [d["req_ids"] for d in brd["decisions_in_review"]] == [["FR-02", "FR-04"]]


# --- closing (§6) ------------------------------------------------------------------------------------------------------
def _finalize():
    return m.ConsolidationFinalize.model_validate(fx.spec("6. Closing a case: `consolidation.finalize`#1") | {
        "round": 1, "review_id": f"rev-{CASE}-r1",
        "basis": [{"kind": k, "key": ids.output_key(CASE, k, 1, "json")} for k in ("brd", "erd")]})


class NoModel:
    calls = []

    def run(self, *a, **kw):
        raise AssertionError("finalize must make no model call")


def test_finalize_makes_no_model_call(world):
    world.layer.run(fx.run_command())
    world.layer.gateway = NoModel()
    world.layer.check_policies = lambda *a, **kw: pytest.fail("finalize must not start the Policy Agent")
    done = world.layer.finalize(_finalize())
    assert isinstance(done, m.ConsolidationCompleted) and done.final and done.run_id is None
    want = fx.spec("6. Closing a case: `consolidation.finalize`#3")
    assert [o.key for o in done.outputs] == [ids.output_key(CASE, k, "final", "json") for k in ("brd", "erd")]
    assert done.usage == {"llm_calls": 0, "guardrails_calls": 1} == want["usage"]
    assert done.review_pack_key == want["review_pack_key"] and all(o.renditions and o.content_sha256 for o in done.outputs)


def test_closed_version_status_closed_not_approved(world):
    world.layer.run(fx.run_command())
    done = world.layer.finalize(_finalize())
    brd = world.objects.json(done.outputs[0].key)
    header = {k: brd[k] for k in ("doc", "version", "case_id", "status", "closed", "open_items")}
    assert header == {"doc": "brd", "version": "final", "case_id": CASE, "status": "closed_not_approved",
                      "closed": {"by_role": "requirement_owner", "reason": "Customer paused the project.", "at_round": 1},
                      "open_items": {"open_questions": ["T11-n1"], "feedback_not_addressed": [], "policy_marks": ["FR-07"],
                                     "unverified": [], "critic_notes": ["cr-r1-01", "cr-r1-03", "cr-r1-04"],
                                     "pending_estimates": ["FR-02", "FR-04", "FR-07", "FR-09"]}}
    assert brd["content_sha256"] == content_hash(brd) == done.outputs[0].content_sha256
    assert "**Status: CLOSED, NOT APPROVED**" in world.objects.get(done.outputs[0].renditions["md"]).decode()
    with pdfplumber.open(io.BytesIO(world.objects.get(done.outputs[0].renditions["pdf"]))) as p:
        assert {"".join(c["text"] for c in page.chars if c["size"] > 50) for page in p.pages} == {"CLOSED, NOT APPROVED"}
    assert world.objects.json(done.review_pack_key)["review_pack_version"] == "final"
