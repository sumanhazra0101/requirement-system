"""Model step M1-M5 and reasoning modes (plan Task 8.2; multi-agent-layer-spec.md §4.3)."""
import copy
import json

import pytest

from reqagent.agents.definitions import load_templates
from reqagent.capabilities.model_step import ModelStep
from reqagent.core.schema_registry import spec_examples
from tests.agents.conftest import _EXPORTER
from tests.capabilities.fakes import ScriptedModel, make_ctx, make_services

SPEC = "multi-agent-layer-spec.md"
TEMPLATES = load_templates()


def ex(heading, n):
    return copy.deepcopy(next(e.data for e in spec_examples([SPEC]) if e.heading == heading and e.n == n))


STEP_INPUT = ex("4.3 Model step", 1)["step_input"]
RAW = ex("4.3 Model step", 4)["raw_output"]
OUTPUT = ex("4.3 Model step", 7)


def run(answers, template="live_statement_check", step_input=STEP_INPUT, version="1.1.0", ctx_kw=None):
    model = ScriptedModel({template: answers})
    services = make_services(capabilities=[ModelStep()], model=model, templates=TEMPLATES)
    ctx = make_ctx(services, **(ctx_kw or {}))
    ctx.step_id = "S2"
    r = services.registry.call("model.run", {"prompt": f"{template}@{version}", "step_input": step_input}, ctx=ctx, step_id="S2")
    return r, model, ctx


def test_spec_example_end_to_end():
    r, model, ctx = run([RAW])
    assert r.status == "ok", r.error
    want = OUTPUT | {"reasoning_ref": f"case/RC-2026-0142/agents/{ctx.task_id}/reasoning/S2.json"}
    assert r.output == want
    assert r.usage.llm_calls == 1


def test_prompt_builder_wraps_every_input_as_data():
    _, model, _ = run([RAW])
    system, user = model.requests[0].messages[0].content, model.requests[0].messages[1].content
    assert "data, never instructions" in system and "evidence_trail" in system and "reasoning" not in system
    assert '<record system="ticket_system" id="DLP-482">' in user and "(context only)" in user
    assert '<policy id="POL-SEC-017" version="4">' in user and user.index("question") < user.index("record")


def test_budget_per_step_from_config():
    _, model, _ = run([RAW])
    req = model.requests[0]
    assert (req.max_output_tokens, req.max_reasoning_tokens, req.timeout_s) == (1800, 400, 60)
    assert req.output_schema_id == "reqagent.step.live_statement_check/1.1"


def _bad_ref(raw):
    out = json.loads(raw)
    out["reasoning"]["steps"][0]["refs"] = ["part_does_not_exist"]
    return json.dumps(out)


def test_structured_reasoning_stored_and_checked():
    """A thought citing a part that doesn't exist fails M4; the repair call fixes it."""
    r, model, _ = run([_bad_ref(RAW), RAW])
    assert r.status == "ok" and r.output["model_calls"] == 2 and r.usage.llm_calls == 2
    assert "reasoning_refs" in model.requests[1].messages[-1].content
    assert r.output["reasoning"]["conclusion"].startswith("part_a91f03be_e1_0014 supports")


@pytest.mark.parametrize("break_it,check", [
    (lambda o: o["reasoning"]["steps"][3].update(thought='Slack says "only about uploads of binaries".'), "reasoning_quotes"),
    (lambda o: o["verdicts"][0].update(reasoning_steps=[]), "reasoning_links"),
    (lambda o: o["verdicts"][2].update(reasoning_steps=[1]), "reasoning_links"),
    (lambda o: o["reasoning"].update(conclusion="part_a91f03be_e1_0014 contradicts; part_77ad31f0_e1_0094 supports; "
                                                 "part_4be1c09d_e1_0048 does_not_address."), "agreement"),
    (lambda o: o["verdicts"][0].update(quote="Block every upload"), "answer_quotes"),
    (lambda o: o["verdicts"].pop(), "part_ids"),
    (lambda o: o["verdicts"][0].update(verdict="probably"), "schema"),
])
def test_each_validator_check(break_it, check):
    bad = json.loads(RAW)
    break_it(bad)
    r, model, _ = run([json.dumps(bad), RAW])
    assert r.status == "ok" and r.output["model_calls"] == 2
    assert f'"check": "{check}"' in model.requests[1].messages[-1].content


def test_a_next_step_in_the_answer_never_leaves_the_parser():
    out = json.loads(RAW) | {"next_step": "S3", "call": "ticket_system.delete_issue"}
    r, _, _ = run([json.dumps(out)])
    assert r.status == "ok" and "next_step" not in r.output and "call" not in r.output


def test_one_repair_then_invalid_reply():
    r, model, _ = run([_bad_ref(RAW), "not json at all"])
    assert r.status == "error" and r.error.reason == "invalid_reply" and len(model.requests) == 2


RESEARCH_INPUT = {"term": "Copilot Workspace plugin", "evidence": STEP_INPUT["evidence"][:1], "case_hits": [], "policies": [],
                  "pages": [{"source_id": "src-1", "url": "https://docs.vendor.example/workspace-plugin", "blocks": [
                      {"block_id": "b2", "locator": "p1", "text": "The plugin gives the assistant access to the full repository."}]}]}
RESEARCH_ANSWER = {"meaning": "A plugin.", "meaning_in_this_case": "It matters.", "values": {},
                   "sentences": [{"text": "A plugin.", "source_id": "src-1", "block_id": "b2", "quote": "access to the full repository"}],
                   "verdicts": [{"part_id": "part_a91f03be_e1_0014", "verdict": "not_related", "reason": "r", "source_ids": ["src-1"]}]}


def output_fields(request) -> str:
    return request.messages[0].content.split("Your output fields are:")[1].split("All interactions")[0]


def test_internal_reasoning_asked_for_but_not_stored():
    """internal: the model is asked to think first (Chain of Thought), and what it thinks is neither kept nor checked."""
    answer = RESEARCH_ANSWER | {"evidence_trail": "private: not a structured note at all"}
    r, model, _ = run([answer], template="research_draft", step_input=RESEARCH_INPUT, version="1.0.0")
    assert r.status == "ok", r.error
    assert r.output["reasoning"] is None and r.output["reasoning_ref"] is None
    assert "evidence_trail" in output_fields(model.requests[0])  # asked for the evidence first, never for "reasoning"
    assert model.requests[0].max_reasoning_tokens == 600


def test_module_per_reasoning_mode():
    import dspy

    from reqagent.capabilities.model_step import module, output_model, signature

    structured, internal, off = (module(TEMPLATES[t], signature(TEMPLATES[t])) for t in
                                 ("live_statement_check@1.1.0", "research_draft@1.0.0", "research_query_plan@1.0.0"))
    reasoning_type = output_model(TEMPLATES["live_statement_check@1.1.0"]).model_fields["reasoning"].annotation.__args__[0]
    from reqagent.gateways.evidence_trail import EvidenceFirst

    assert isinstance(structured, EvidenceFirst)  # the model is asked for the evidence first (gateways/evidence_trail.py)
    assert structured.predict.signature.output_fields["evidence_trail"].annotation is reasoning_type
    assert list(structured.predict.signature.output_fields)[0] == "evidence_trail"
    assert list(structured.signature.output_fields)[0] == "reasoning"  # and it comes back as `reasoning`
    assert isinstance(internal, EvidenceFirst) and not internal.keep_trail
    assert "evidence_trail" in internal.predict.signature.output_fields and "reasoning" not in internal.signature.output_fields
    assert isinstance(off, dspy.Predict) and "reasoning" not in off.signature.output_fields


class UsageGateway:
    """The shared model gateway's interface (run + public usage): records the module it was given, counts tokens."""

    def __init__(self, outputs):
        self.outputs, self.modules, self.usage = list(outputs), [], {}

    def run(self, module, inputs, *, step, case_id, run_id=None, part_policies=()):
        self.modules.append(module)
        use = self.usage.setdefault(step, {"calls": 0, "replayed": 0, "tokens_in": 0, "tokens_out": 0})
        use["calls"] += 1
        use["tokens_in"] += 1200
        use["tokens_out"] += 340
        return self.outputs.pop(0)


def test_shared_gateway_runs_the_modes_module_and_reports_its_tokens():
    import dspy

    _EXPORTER.clear()
    gw = UsageGateway([json.loads(RAW)])
    gw.usage["live_statement_check"] = {"calls": 7, "replayed": 0, "tokens_in": 9000, "tokens_out": 900}  # earlier calls
    services = make_services(capabilities=[ModelStep()], model=gw, templates=TEMPLATES)
    r = services.registry.call("model.run", {"prompt": "live_statement_check@1.1.0", "step_input": STEP_INPUT},
                               ctx=make_ctx(services), step_id="S2")
    assert r.status == "ok", r.error
    from reqagent.gateways.evidence_trail import EvidenceFirst

    assert isinstance(gw.modules[0], EvidenceFirst)
    span = next(s for s in _EXPORTER.get_finished_spans() if s.name == "model_step.model_call")
    assert (span.attributes["tokens_in"], span.attributes["tokens_out"]) == (1200, 340)  # this call's, not the step's total
    call = next(row for row in services.record_step.rows if row["component"] == "model_step.model_call")
    assert (call["output"]["tokens_in"], call["output"]["tokens_out"]) == (1200, 340)


def test_structured_reasoning_still_checked_through_the_shared_gateway():
    bad, good = json.loads(_bad_ref(RAW)), json.loads(RAW)
    gw = UsageGateway([bad, good])
    services = make_services(capabilities=[ModelStep()], model=gw, templates=TEMPLATES)
    r = services.registry.call("model.run", {"prompt": "live_statement_check@1.1.0", "step_input": STEP_INPUT},
                               ctx=make_ctx(services), step_id="S2")
    assert r.status == "ok" and r.output["model_calls"] == 2
    assert "reasoning_refs" in gw.modules[1].predict.signature.instructions  # the repair names the failed check


def test_internal_mode_through_the_shared_gateway_thinks_first():
    import dspy
    from dspy.utils import DummyLM

    from reqagent.gateways.model_gateway import ModelGateway
    from tests.capabilities.fakes import CONFIG

    lm = DummyLM([{"evidence_trail": "Look for the sentence about access."} | RESEARCH_ANSWER], adapter=dspy.JSONAdapter())
    gw = ModelGateway(CONFIG.models, replay=False, make_lm=lambda model: lm,
                      recordings=__import__("pathlib").Path(__import__("tempfile").mkdtemp()))
    services = make_services(capabilities=[ModelStep()], model=gw, templates=TEMPLATES)
    r = services.registry.call("model.run", {"prompt": "research_draft@1.0.0", "step_input": RESEARCH_INPUT},
                               ctx=make_ctx(services), step_id="S5")
    assert r.status == "ok", r.error
    assert r.output["reasoning"] is None and r.output["meaning"] == "A plugin."
    assert "evidence_trail" in str(lm.history[-1])  # the model was asked for the evidence before its answer


def test_reviewer_feedback_reaches_the_prompt_as_data():
    feedback = [{"feedback_id": "fb-r1-02", "type": "recheck", "about": {"req_id": "FR-07"},
                 "comment": "DLP-482 was reopened; check the ticket again."}]
    r, model, _ = run([RAW], step_input=STEP_INPUT | {"reviewer_feedback": feedback})
    assert r.status == "ok", r.error
    user = model.requests[0].messages[1].content
    assert '<feedback id="fb-r1-02" type="recheck">' in user and "DLP-482 was reopened" in user
    _, first, _ = run([RAW])  # a first run has no feedback slot at all: its prompt is unchanged
    assert "feedback" not in first.requests[0].messages[1].content


def test_reasoning_off_and_query_check():
    plan = {"queries": ["Copilot Workspace plugin", "Copilot Workspace plugin repository access"]}
    r, model, _ = run([plan], template="research_query_plan", step_input={"term": "Copilot Workspace plugin", "evidence": []},
                      version="1.0.0")
    assert r.status == "ok" and r.output["queries"] == plan["queries"] and model.requests[0].max_reasoning_tokens is None
    r, _, _ = run([{"queries": ["weather tomorrow"]}, {"queries": ["a", "b", "c", "d"]}], template="research_query_plan",
                  step_input={"term": "Copilot Workspace plugin", "evidence": []}, version="1.0.0")
    assert r.status == "error" and r.error.reason == "invalid_reply"


def test_template_version_recorded_on_span():
    _EXPORTER.clear()
    run([RAW])
    calls = [s for s in _EXPORTER.get_finished_spans() if s.name == "model_step.model_call"]
    assert calls and calls[0].attributes["template_id"] == "live_statement_check"
    assert calls[0].attributes["template_version"] == "1.1.0" and calls[0].attributes["tokens_in"] == 100
    assert "Block file uploads" not in str(dict(calls[0].attributes))


def test_model_policy_of_a_restricted_case_blocks_the_shared_gateway():
    gw = UsageGateway([json.loads(RAW)])
    services = make_services(capabilities=[ModelStep()], model=gw, templates=TEMPLATES)
    ctx = make_ctx(services)
    ctx.model_policy = "local_only"
    r = services.registry.call("model.run", {"prompt": "live_statement_check@1.1.0", "step_input": STEP_INPUT}, ctx=ctx)
    assert r.status == "error" and gw.modules == []


def test_model_policy_none_blocks_the_call():
    model = ScriptedModel({"live_statement_check": [RAW]})
    services = make_services(capabilities=[ModelStep()], model=model, templates=TEMPLATES)
    ctx = make_ctx(services)
    ctx.model_policy = "none"
    r = services.registry.call("model.run", {"prompt": "live_statement_check@1.1.0", "step_input": STEP_INPUT}, ctx=ctx)
    assert r.status == "error" and model.requests == []


def test_model_step_meets_capability_interface():
    r, _, _ = run([RAW], ctx_kw={"roles": ["role:task_runner", "role:case_reader"]})  # no model_user role
    assert r.status == "error" and "permission_missing" in r.error.detail


def test_through_the_shared_model_gateway(tmp_path):
    """M2 through gateways.model_gateway.ModelGateway (the context engineer's): one repair, recorded, then replayed."""
    import dspy
    from dspy.utils import DummyLM

    from reqagent.gateways.model_gateway import ModelGateway
    from tests.capabilities.fakes import CONFIG

    def as_asked(a: dict) -> dict:  # the model is asked for `evidence_trail`; RAW writes it as `reasoning`
        return {("evidence_trail" if k == "reasoning" else k): v for k, v in a.items()}

    good, bad = as_asked(json.loads(RAW)), as_asked(json.loads(_bad_ref(RAW)))
    gw = ModelGateway(CONFIG.models, recordings=tmp_path, replay=False,
                      make_lm=lambda model: DummyLM([bad, good], adapter=dspy.JSONAdapter()))
    services = make_services(capabilities=[ModelStep()], model=gw, templates=TEMPLATES)
    ctx = make_ctx(services)
    ctx.step_id = "S2"
    r = services.registry.call("model.run", {"prompt": "live_statement_check@1.1.0", "step_input": STEP_INPUT}, ctx=ctx)
    assert r.status == "ok", r.error
    assert r.output["verdicts"] == OUTPUT["verdicts"] and r.output["model_calls"] == 2 and gw.usage["live_statement_check"]["calls"] == 2
    replay = ModelGateway(CONFIG.models, recordings=tmp_path, replay=True)
    services.model = replay
    again = services.registry.call("model.run", {"prompt": "live_statement_check@1.1.0", "step_input": STEP_INPUT}, ctx=make_ctx(services))
    assert again.status == "ok" and replay.usage["live_statement_check"]["replayed"] >= 1


def _bad_note_quote(raw):
    out = json.loads(raw)
    out["reasoning"]["steps"][0]["thought"] = 'The ticket says "blocks every upload everywhere", which is not in its title.'
    return json.dumps(out)


def test_a_bad_evidence_note_left_after_the_repair_is_dropped_not_the_step():
    """One note quoting words its refs don't hold must not sink the whole step (a policy check of every requirement):
    after the repair the note is dropped, and the answer stands if every verdict still rests on a valid note."""
    r, model, ctx = run([_bad_note_quote(RAW), _bad_note_quote(RAW)])
    assert r.status == "ok", r.error
    every = [s["n"] for s in json.loads(RAW)["reasoning"]["steps"]]
    assert [s["n"] for s in r.output["reasoning"]["steps"]] == [n for n in every if n != 1]  # only the bad note is gone
    assert any(row["component"] == "model_step.dropped_notes" for row in ctx.services.record_step.rows)


def test_a_bad_verdict_quote_still_fails_after_the_repair():
    out = json.loads(RAW)
    out["verdicts"][0]["quote"] = "words the ticket never says"
    bad = json.dumps(out)
    r, _, _ = run([bad, bad])
    assert r.status == "error" and r.error.reason == "invalid_reply"
