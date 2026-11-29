"""Model step: one model call, from a fixed prompt template to a checked, structured output
(multi-agent-layer-spec.md §4.3; plan Task 8.2). Every model call of every agent goes through it.

M1 prompt_builder: a DSPy signature from the template in configuration (config/agents/templates) and the module for its
   reasoning mode (see `module`); DSPy's JSONAdapter writes the messages, with every input wrapped as data. On a re-run the
   reviewer's feedback is one more input, as data.
M2 model_call: the model gateway, under the case's model policy and the template's token budgets; the tokens are the
   gateway's own count for the call.
M3 output_parser: the JSONAdapter's parser.
M4 output_validator: the template's output schema (unknown fields are refused, so an answer can't carry a "next step"),
   part IDs, answer quotes, and for `structured` reasoning: refs, quoted words, links and agreement.
M5 repair: one more call with the errors added; then the step fails with `invalid_reply`.
Reasoning modes: `structured` (Chain of Thought with the typed reasoning: stored and checked, never evidence), `internal`
(Chain of Thought: the model thinks first, natively when the provider can; not stored, not checked), `off` (Predict)."""
import json
import re
import time

import dspy

from reqagent.gateways.evidence_trail import EvidenceFirst

from reqagent.capabilities.base import Capability, CapabilityFailed, Ctx
from reqagent.capabilities.rules import part_text
from reqagent.capabilities.schemas import (Message, ModelRequest, ModelStepOutput, OutputError, ParsedOutput, Prompt,
                                           PromptInput, ValidationResult)
from reqagent.core.enums import ReasonCode
from reqagent.core.schema_registry import REGISTRY, load_all

QUOTED = re.compile(r"[\"“]([^\"”]{3,})[\"”]")


# --- rendering inputs as data ---------------------------------------------------------------------------------------
def _record(r: dict) -> str:
    fields = "".join(f"\n{k}: {', '.join(map(str, v)) if isinstance(v, list) else v}" for k, v in r.get("fields", {}).items())
    return (f'<record system="{r.get("system")}" id="{r.get("entity_id")}">\ntitle: {r.get("title")}\n'
            f'status: {r.get("status")}{fields}\n</record>')


def _parts(parts: list) -> str:
    out = []
    for p in parts or []:
        text = "\n".join(c["text"] for c in p.get("llm_content", []) if c.get("type") == "text") if "llm_content" in p else \
            f'<part id="{p["part_id"]}">\n{p.get("text", "")}\n</part>'
        out.append(text + (" (context only)" if p.get("role") == "context" else ""))
    return "\n".join(out)


def _policies(policies: list) -> str:
    return "\n".join(f'<policy id="{p["policy_id"]}" version="{p["version"]}">\n{p["statement"]}\n</policy>'
                     for p in policies or [] if isinstance(p, dict))


def _candidates(items: list) -> str:
    return "\n".join(f'<candidate id="{c["doc_id"]}" kind="{c.get("source_kind")}">\n{c["text"]}\n</candidate>' for c in items or [])


def _pages(pages: list) -> str:
    return "\n".join(f'<page source="{p["source_id"]}" url="{p["url"]}">\n' +
                     "\n".join(f'<block id="{p["source_id"]}-{b["block_id"]}">{b["text"]}</block>' for b in p["blocks"]) +
                     "\n</page>" for p in pages or [])


def _feedback(items: list) -> str:
    return "\n".join(f'<feedback id="{f["feedback_id"]}" type="{f.get("type")}">\n{f.get("comment", "")}\n</feedback>'
                     for f in items or [])


def _requirement(r: dict) -> str:
    return f'<requirement id="{r["req_id"]}">\n{r["text"]}\nfields: {json.dumps(r.get("fields", {}))}\n</requirement>'


RENDER = {"text": lambda v: "" if v is None else str(v), "record": lambda v: _record(v) if v else "(no record)",
          "parts": _parts, "policies": _policies, "candidates": _candidates, "pages": _pages, "requirement": _requirement,
          "feedback": _feedback,
          "json": lambda v: json.dumps(v, ensure_ascii=False)}


def template(ctx: Ctx, name: str) -> dict:
    tpl = ctx.services.templates.get(name)
    if tpl is None:
        raise CapabilityFailed(ReasonCode.internal_error, f"no prompt template {name}")
    return tpl


def output_model(tpl: dict):
    load_all()
    return REGISTRY[tpl["output_schema"]].model


def slots(tpl: dict, step_input: dict) -> dict[str, str]:
    """The template's input slots, and on a re-run the reviewer's feedback (a first run's prompt is unchanged)."""
    return tpl["inputs"] | ({"reviewer_feedback": "feedback"} if step_input.get("reviewer_feedback") else {})


def signature(tpl: dict, inputs: dict | None = None) -> type[dspy.Signature]:
    """The step's inputs and answer fields. The reasoning field is the module's (see `module`)."""
    model = output_model(tpl)
    fields = {name: (str, dspy.InputField()) for name in inputs or tpl["inputs"]}
    fields |= {name: (f.annotation, dspy.OutputField()) for name, f in model.model_fields.items() if name != "reasoning"}
    return dspy.Signature(fields, " ".join(tpl["instructions"].split()))


def module(tpl: dict, sig) -> dspy.Module:
    """The DSPy module for the template's reasoning mode (§4.3). `structured`: Chain of Thought whose reasoning is the
    template's typed reasoning (first among the outputs), parsed and checked with the answer. `internal`: plain Chain of
    Thought, so the model thinks before answering (natively when the provider can); what it thinks is dropped. `off`:
    Predict. `module.signature` is what the answer is parsed and checked against, and what the gateway records it under."""
    mode = tpl["reasoning"]["mode"]
    if mode == "off":
        return dspy.Predict(sig)
    if mode == "structured":
        return EvidenceFirst(sig, output_model(tpl).model_fields["reasoning"].annotation.__args__[0])
    return EvidenceFirst(sig, keep_trail=False)  # internal: the evidence is written first, then dropped


# --- the components ---------------------------------------------------------------------------------------------------
def prompt_builder(inputs: PromptInput, tpl: dict, ctx: Ctx, mod, values: dict) -> Prompt:
    """M1: fixed template text; only the input slots are filled, each wrapped as data. The messages ask for what the
    module asks for, so in both Chain of Thought modes the model is asked to reason first."""
    ctx.require("read", "agent_directory", "prompt_builder", target=inputs.prompt)
    p = dspy.JSONAdapter().format(getattr(mod, "predict", mod).signature, [], values)
    messages = [Message(role="system", content=p.system)] + \
        [Message(role=msg.role, content="".join(part.text for part in msg.parts)) for msg in p.messages]
    if inputs.repair_errors:
        messages.append(Message(role="user", content="Your last answer failed these checks. Answer again, fixing them:\n" +
                                json.dumps(inputs.repair_errors, ensure_ascii=False)))
    return Prompt(messages=messages, output_schema_id=tpl["output_schema"], output_schema=output_model(tpl).model_json_schema(),
                  prompt_version=inputs.prompt)


def model_call(prompt: Prompt, tpl: dict, ctx: Ctx, step_id: str, sig=None, values: dict | None = None, errors=None):
    """M2: the model gateway is the single way to any model; it enforces the case's model policy. The shared gateway
    (gateways.model_gateway.ModelGateway: providers, fallback, recordings, replay) runs the DSPy signature on the input
    values; a gateway with complete(ModelRequest) gets the messages M1 wrote."""
    ctx.require("call", "model_gateway", "model_call", target=prompt.prompt_version)
    if ctx.model_policy != "external_allowed":  # set from the case by the shell (A2); the gateway sends to external models
        raise CapabilityFailed(ReasonCode.internal_error, f"the case's model policy ({ctx.model_policy}) allows no model call")
    if ctx.services.model is None:
        raise CapabilityFailed(ReasonCode.tool_unavailable, "no model gateway")
    req = ModelRequest(model_policy=ctx.model_policy, messages=prompt.messages, output_schema_id=prompt.output_schema_id,
                       max_output_tokens=tpl.get("max_output_tokens", 1800),
                       max_reasoning_tokens=tpl["reasoning"].get("max_tokens") if tpl["reasoning"]["mode"] != "off" else None,
                       timeout_s=tpl.get("timeout_s", 60), task_id=ctx.task_id, step_id=step_id)
    gateway = ctx.services.model
    try:
        if hasattr(gateway, "run"):
            return _shared_gateway(gateway, tpl, ctx, sig, values, errors)
        return gateway.complete(req)
    except CapabilityFailed:
        raise
    except (TimeoutError, ConnectionError, OSError) as e:
        raise CapabilityFailed(ReasonCode.tool_unavailable, f"model gateway: {e}") from None


def _shared_gateway(gateway, tpl: dict, ctx: Ctx, sig, values: dict, errors):
    from reqagent.capabilities.schemas import ModelResponse
    from reqagent.gateways.model_gateway import ModelCallFailed

    if errors:  # M5: the same signature with the failed checks added to its instructions
        sig = sig.with_instructions(sig.instructions + " Your last answer failed these checks; answer again, fixing them: " +
                                    json.dumps([e.model_dump(exclude_none=True) for e in errors], ensure_ascii=False))
    step = tpl["name"]
    # ponytail: the gateway counts tokens per step, not per call; two tasks running the same template at once on one
    # gateway can swap counts. A per-call usage in the gateway's return would fix it.
    before = dict(gateway.usage.get(step, {}))
    start = time.perf_counter()
    try:
        outputs = gateway.run(module(tpl, sig), values, step=step, case_id=ctx.case_id, run_id=ctx.run_id,
                              part_policies=(ctx.model_policy,))
        raw = json.dumps(outputs, ensure_ascii=False)
    except ModelCallFailed as e:
        if e.reason != ReasonCode.invalid_reply:
            raise CapabilityFailed(e.reason, e.detail) from None
        raw = ""  # the answer didn't parse: M3 reports it, and M5 repairs it once
    after = gateway.usage.get(step, {})
    return ModelResponse(raw_output=raw, model_ref="model_gateway",
                         tokens_in=after.get("tokens_in", 0) - before.get("tokens_in", 0),
                         tokens_out=after.get("tokens_out", 0) - before.get("tokens_out", 0),
                         latency_ms=(time.perf_counter() - start) * 1000)


def output_parser(raw: str, sig) -> ParsedOutput:
    """M3: parse with DSPy's JSONAdapter; plain JSON is accepted too."""
    try:
        parsed = dspy.JSONAdapter().parse(sig, raw)
        return ParsedOutput(parsed={k: _plain(v) for k, v in parsed.items()}, parse_error=None)
    except Exception as e:  # noqa: BLE001 - any parse failure is a parse error for M5
        try:
            return ParsedOutput(parsed=json.loads(raw), parse_error=None)
        except json.JSONDecodeError:
            return ParsedOutput(parsed=None, parse_error=str(e).splitlines()[0][:300])


def _plain(v):
    if hasattr(v, "model_dump"):
        return v.model_dump(mode="json")
    if isinstance(v, list):
        return [_plain(x) for x in v]
    return v


def _ref_texts(step_input: dict) -> dict[str, str]:
    """Every ID a thought may name, with the text a quote in it must come from."""
    out = {}
    for p in step_input.get("evidence", []) or []:
        out[p["part_id"]] = part_text(p) if "llm_content" in p else p.get("text", "")
    rec = step_input.get("record") or {}
    if rec:
        for k in ("title", "status"):
            out[f"record.{k}"] = str(rec.get(k, ""))
        for k, v in rec.get("fields", {}).items():
            out[f"record.{k}"] = " ".join(map(str, v)) if isinstance(v, list) else str(v)
    for c in (step_input.get("candidates") or []) + (step_input.get("case_hits") or []):
        out[c["doc_id"]] = c["text"]
    for page in step_input.get("pages") or []:
        for b in page["blocks"]:
            out[f"{page['source_id']}-{b['block_id']}"] = b["text"]
    for p in step_input.get("policies") or []:
        if isinstance(p, dict):
            out[p["policy_id"]] = f"{p.get('title', '')} {p['statement']}"
    req = step_input.get("requirement")
    if req:
        out[req["req_id"]] = req["text"]
    for f in step_input.get("reviewer_feedback") or []:
        out[f["feedback_id"]] = f.get("comment", "")
    return out


def output_validator(parsed: dict, step_input: dict, tpl: dict) -> ValidationResult:
    """M4: the answer, then (structured mode) the reasoning."""
    errors: list[OutputError] = []
    model = output_model(tpl)
    try:
        answer = model.model_validate(parsed).model_dump(mode="json")
    except Exception as e:  # noqa: BLE001 - every schema error is listed for the repair
        msgs = [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in getattr(e, "errors", lambda: [])()[:5]] or [str(e)]
        return ValidationResult(valid=False, errors=[OutputError(check="schema", detail=d) for d in msgs],
                                checked={"answer": ["schema"]})
    spec = tpl.get("answer", {})
    items = answer.get(spec.get("items", ""), []) if spec.get("items") else []
    item_key, label = spec.get("item_id"), spec.get("label")
    checked = ["schema"]
    if item_key == "part_id":
        checked.append("part_ids")
        evidence = [p["part_id"] for p in step_input.get("evidence", []) if p.get("role") == "evidence"]
        known = {p["part_id"] for p in step_input.get("evidence", [])}
        got = [i["part_id"] for i in items]
        for pid in got:
            if pid not in known:
                errors.append(OutputError(check="part_ids", detail=f"{pid} is not an evidence part of the step input"))
        for pid in evidence:
            if got.count(pid) != 1:
                errors.append(OutputError(check="part_ids", detail=f"{pid} needs exactly one answer, has {got.count(pid)}"))
    texts = _ref_texts(step_input)
    quotes = spec.get("quotes")
    if quotes:
        checked.append("answer_quotes")
    for i in items if quotes == "record_field" else []:
        if i.get("quote") and _norm(i["quote"]) not in _norm(texts.get(f"record.{i.get('record_field')}", "")):
            errors.append(OutputError(check="answer_quotes", detail=f"quote for {i['part_id']} is not in record.{i.get('record_field')}"))
    for mt in answer.get("matches", []) if quotes == "candidates" else []:
        if _norm(mt["quote"]) not in _norm(texts.get(mt["doc_id"], "")):
            errors.append(OutputError(check="answer_quotes", detail=f"quote for {mt['doc_id']} is not in that candidate"))
    for r in items if quotes == "requirement_policy" else []:
        if _norm(r["requirement_quote"]) not in _norm(texts.get(r["req_id"], "")):
            errors.append(OutputError(check="answer_quotes", detail=f"requirement_quote is not in {r['req_id']}"))
        if _norm(r["policy_quote"]) not in _norm(texts.get(r["policy_id"], "")):
            errors.append(OutputError(check="answer_quotes", detail=f"policy_quote is not in {r['policy_id']}"))
    if term_key := spec.get("queries_contain"):
        checked.append("queries")
        words = {w.lower() for w in re.findall(r"\w+", str(step_input.get(term_key, ""))) if len(w) > 2}
        for q in answer.get("queries", []):
            if not words & {w.lower() for w in re.findall(r"\w+", q)}:
                errors.append(OutputError(check="queries", detail=f"query {q!r} has no word of the term"))
    reasoning_checked = []
    if tpl["reasoning"]["mode"] == "structured":
        reasoning_checked = ["refs", "quotes", "links", "agreement"]
        errors += _check_reasoning(parsed.get("reasoning"), items, item_key, label, texts, answer)
    return ValidationResult(valid=not errors, errors=errors, checked={"answer": checked, "reasoning": reasoning_checked})


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def _check_reasoning(reasoning, items, item_key, label, texts, answer) -> list[OutputError]:
    if not reasoning or not reasoning.get("steps"):
        return [OutputError(check="reasoning", detail="structured mode needs numbered reasoning steps")]
    errors, steps = [], {s["n"]: s for s in reasoning["steps"]}
    for s in reasoning["steps"]:
        for ref in s["refs"]:
            if ref not in texts:
                errors.append(OutputError(check="reasoning_refs", step=s["n"], detail=f"{ref} is not in the step input"))
        for q in QUOTED.findall(s["thought"]):
            if not any(_norm(q.rstrip(".")) in _norm(texts.get(ref, "")) for ref in s["refs"]):
                errors.append(OutputError(check="reasoning_quotes", step=s["n"], detail=f"quoted phrase not found in {s['refs']}"))
    for i in items:
        own = i.get(item_key)
        used = i.get("reasoning_steps", [])
        if not used or any(n not in steps for n in used):
            errors.append(OutputError(check="reasoning_links", detail=f"{own} names no existing reasoning step"))
        elif not any(own in steps[n]["refs"] or any(r in steps[n]["refs"] for r in i.get("source_ids", [])) for n in used):
            errors.append(OutputError(check="reasoning_links", detail=f"no reasoning step of {own} refers to it"))
        clauses = [c for c in re.split(r"[;.]\s*", reasoning.get("conclusion", "")) if own and own in c]
        if label and clauses and not any(i[label] in c for c in clauses):
            errors.append(OutputError(check="agreement", detail=f"the conclusion does not give {i[label]} for {own}"))
        if label and not clauses:
            errors.append(OutputError(check="agreement", detail=f"the conclusion does not mention {own}"))
    return errors


NOTE_CHECKS = {"reasoning_refs", "reasoning_quotes"}


def drop_bad_notes(parsed: dict, errors: list[OutputError], tpl: dict) -> dict | None:
    """The answer without the evidence notes that failed their own checks, or None when other checks failed too
    (a verdict's quote, the schema, a link): those are the answer itself, never dropped."""
    bad = {e.step for e in errors if e.check in NOTE_CHECKS and e.step is not None}
    if not bad or any(e.check not in NOTE_CHECKS for e in errors):
        return None
    out = json.loads(json.dumps(parsed))
    out["reasoning"]["steps"] = [s for s in out["reasoning"]["steps"] if s["n"] not in bad]
    items = tpl.get("answer", {}).get("items")
    for i in out.get(items, []) if items else []:
        i["reasoning_steps"] = [n for n in i.get("reasoning_steps", []) if n not in bad]
    return out


def _quotes(answer: dict, step_input: dict, tpl: dict) -> list[dict]:
    rec = step_input.get("record") or {}
    if tpl.get("answer", {}).get("quotes") != "record_field" or not rec:
        return []
    seen, out = set(), []
    for v in answer.get(tpl["answer"]["items"], []):
        if v.get("quote") and (v["record_field"], v["quote"]) not in seen:
            seen.add((v["record_field"], v["quote"]))
            out.append({"source": f"{rec['system']}:{rec['entity_id']}", "field": v["record_field"], "quote": v["quote"]})
    return out


class ModelStep(Capability):
    """model.run: M1-M5 for one template (§4.3)."""
    call_name = "model.run"
    capability = "model_step"
    input_model = PromptInput
    output_model = ModelStepOutput
    spend = "llm_call"
    binding = {"prompt_builder": ("read", "agent_directory"), "model_call": ("call", "model_gateway"),
               "output_parser": None, "output_validator": None, "repair": None}

    def run(self, inputs: PromptInput, ctx: Ctx):
        tpl = template(ctx, inputs.prompt)
        step_id = ctx.step_id or ""
        name, version = inputs.prompt.split("@")
        attrs = {"template_id": name, "template_version": version}
        kinds = slots(tpl, inputs.step_input)
        sig = signature(tpl, kinds)
        mod = module(tpl, sig)
        values = {name: RENDER[kind](inputs.step_input.get(name)) for name, kind in kinds.items()}
        prompt = ctx.run_component("model_step.prompt_builder", lambda: prompt_builder(inputs, tpl, ctx, mod, values), inputs,
                                   **attrs)
        calls, errors = 0, []
        for attempt in range(2):  # the first call, and one repair (M5)
            if attempt:
                ctx.budget.charge("llm_call", step_id=step_id)
                prompt = ctx.run_component("model_step.repair", lambda: prompt.model_copy(update={"messages": prompt.messages + [
                    Message(role="user", content="Your last answer failed these checks. Answer again, fixing them:\n" +
                            json.dumps([e.model_dump(exclude_none=True) for e in errors], ensure_ascii=False))]}),
                    {"errors": [e.model_dump() for e in errors]}, **attrs)
            start = time.perf_counter()
            with ctx.span("model_step.model_call", **attrs) as sp:
                try:
                    response = model_call(prompt, tpl, ctx, step_id, sig, values, errors if attempt else None)
                except CapabilityFailed as e:
                    sp.fail(e.reason)
                    raise
                sp.set(tokens_in=response.tokens_in, tokens_out=response.tokens_out, model=response.model_ref,
                       duration_ms=round((time.perf_counter() - start) * 1000, 3))
            ctx.record("model_step.model_call", {"messages": len(prompt.messages), "prompt": inputs.prompt}, response)
            calls += 1
            parsed = ctx.run_component("model_step.output_parser", lambda: output_parser(response.raw_output, mod.signature),
                                       {"raw_output": response.raw_output}, **attrs)
            if parsed.parse_error:
                errors = [OutputError(check="parse", detail=parsed.parse_error)]
                continue
            check = ctx.run_component("model_step.output_validator",
                                      lambda: output_validator(parsed.parsed, inputs.step_input, tpl), parsed, **attrs)
            if not check.valid and attempt and (trimmed := drop_bad_notes(parsed.parsed, check.errors, tpl)):
                # after the repair, notes that still quote or cite what their refs don't hold are dropped, not the step;
                # the answer stands only if every verdict still rests on a valid note
                again = output_validator(trimmed, inputs.step_input, tpl)
                if again.valid:
                    ctx.record("model_step.dropped_notes", {"errors": [e.model_dump() for e in check.errors]},
                               {"dropped": sorted({e.step for e in check.errors if e.step is not None})})
                    parsed, check = parsed.model_copy(update={"parsed": trimmed}), again
            if check.valid:
                answer = output_model(tpl).model_validate(parsed.parsed).model_dump(mode="json")
                reasoning = answer.pop("reasoning", None)
                structured = tpl["reasoning"]["mode"] == "structured"
                ref = f"case/{ctx.case_id}/agents/{ctx.task_id}/reasoning/{step_id}.json" if structured else None
                return answer | {"quotes": _quotes(answer, inputs.step_input, tpl), "model_calls": calls,
                                 "reasoning": reasoning if structured else None, "reasoning_ref": ref}
            errors = check.errors
        with ctx.span("model_step.repair", **attrs) as sp:
            sp.fail(ReasonCode.invalid_reply)
        raise CapabilityFailed(ReasonCode.invalid_reply, "the model's answer failed its checks after one repair: " +
                               "; ".join(f"{e.check}: {e.detail}" for e in errors[:3]))


def template_name(req: ModelRequest) -> str:
    """The template a request comes from: reqagent.step.<name>/<version> names it."""
    return req.output_schema_id.removeprefix("reqagent.step.").split("/")[0]
