"""K2 Requirement drafter (consolidation-layer-spec.md K2, §5.2): a model step, `structured` reasoning, one call per topic
that has results. Topics that are only open questions are not drafted.

Each call is checked by code before anything else sees it (multi-agent-layer-spec.md §4.3 M4): the answer must fit the
schema (so every requirement has a rationale and no estimate), every reasoning ref must name something in the input,
every requirement's reasoning_steps must name thoughts that exist, the type and fields must come from configuration.
A failing answer is repaired once with the errors listed; a topic that still fails is "not drafted" (§10). The model
gateway being unavailable fails the round (tool_unavailable).

Requirement IDs (plan GAP-018): the model proposes an ID; code keeps it only if no other topic owns it in the previous
round's provenance index and it isn't used twice, otherwise it gives the next free number. So IDs stay stable across
rounds with no other store."""
import json
from dataclasses import dataclass, field

from pydantic import ValidationError

from reqagent.consolidation import Failed, brain, keys
from reqagent.consolidation import schemas as s
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed
from reqagent.observability import tracing

STEP = "draft_requirements"


@dataclass
class Drafted:
    outputs: dict[str, s.DraftOutput] = field(default_factory=dict)  # topic_id -> the checked answer
    not_drafted: list[str] = field(default_factory=list)
    calls: int = 0

    @property
    def requirements(self) -> list[s.Requirement]:
        return [r for out in self.outputs.values() for r in out.requirements]


def draft_input(topic: s.IntakeTopic, intake: s.Intake, src, config, *, errors=(), previous=(), decisions=(),
                extra_policies=()) -> s.DraftInput:
    _, template_id = brain.module(config, STEP)
    policies = {p.policy_id: p for p in [*src.topic_policies.get(topic.topic_id, []), *extra_policies]}
    return s.DraftInput(prompt=template_id, topic=topic, results={t: intake.results[t] for t in topic.task_results},
                        policies=list(policies.values()), decisions=list(decisions), previous=list(previous),
                        requirement_types=config.playbook.requirement_types, fields_allowed=config.playbook.fields_allowed,
                        errors=list(errors))


def _known_refs(inp: s.DraftInput) -> set[str]:
    refs = {x.part_id for x in inp.topic.members} if inp.topic else set()
    for tid, res in inp.results.items():
        refs |= {tid, "search_record"} | {f"{tid}:{x.source_id}" for x in res.sources} | {f"{tid}:search_record"}
    return refs | {p.policy_id for p in inp.policies} | {d.feedback_id for d in inp.decisions} | {p.req_id for p in inp.previous}


def _problems(out: s.DraftOutput, inp: s.DraftInput) -> list[str]:
    known, errs = _known_refs(inp), []
    thoughts = {t.n for t in out.reasoning.steps} if out.reasoning else set()
    for t in out.reasoning.steps if out.reasoning else []:
        errs += [f"thought {t.n} names {r}, which is not in the input" for r in t.refs if r not in known]
    topic_id = inp.topic.topic_id if inp.topic else inp.topic_id
    for r in out.requirements:
        if missing := sorted(set(r.reasoning_steps) - thoughts):
            errs.append(f"{r.req_id} names thoughts {missing} that don't exist")
        if topic_id not in r.topic_ids and r.req_id not in {p.req_id for p in inp.previous}:  # §5.1: an answer may amend others
            errs.append(f"{r.req_id} does not name its topic {topic_id}")
        if r.type not in inp.requirement_types:
            errs.append(f"{r.req_id} has type {r.type!r}, not one of {inp.requirement_types}")
        if extra := sorted(set(r.fields) - set(inp.fields_allowed)):
            errs.append(f"{r.req_id} has fields that are not allowed: {extra}")
        if r.req_id.startswith("NFR") != (r.type == "non_functional"):
            errs.append(f"{r.req_id}: NFR IDs are for non_functional requirements, FR IDs for the others")
    quotes = {}  # each topic item's words, by part: a context note copies its words from one of them
    for x in inp.topic.members if inp.topic else []:
        quotes.setdefault(x.part_id, []).append(" ".join(x.quote.split()))
    for n in out.context_notes:
        if not any(" ".join(n.quote.split()) in q for q in quotes.get(n.part_id, [])):
            errs.append(f"context note {n.quote[:60]!r} is not copied word for word from an item of part {n.part_id}")
    return errs


def draft_topic(inp: s.DraftInput, *, gateway, config, case_id: str, run_id: str | None, part_policies=()) -> tuple[s.DraftOutput | None, int, list[str]]:
    """One call, then one repair carrying the errors. Returns the checked answer (or None), the calls made, the problems."""
    module, _ = brain.module(config, STEP)
    errors, problems = list(inp.errors), []
    for calls in (1, 2):
        try:
            raw = gateway.run(module, {"draft_input": inp.model_copy(update={"errors": errors}).model_dump(mode="json", by_alias=True)},
                              step=STEP, case_id=case_id, run_id=run_id, part_policies=part_policies)
            out = s.DraftOutput(reasoning=raw.get("reasoning"), requirements=raw.get("requirements") or [],
                                context_notes=raw.get("context_notes") or [])
            # a topic drafted on a reviewer's decision alone (an answered question) may add nothing
            problems = _problems(out, inp) or ([] if out.requirements or (inp.decisions and not inp.results) else ["the answer has no requirements"])
        except ModelCallFailed as e:
            if e.reason == ReasonCode.limit_reached:
                return None, calls, [e.detail]
            if e.reason != ReasonCode.invalid_reply:
                raise Failed(e.reason, e.detail) from e
            problems = [f"the answer did not parse: {e.detail}"]
        except ValidationError as e:
            problems = [f"the answer does not fit the output schema: {err['loc']}: {err['msg']}" for err in e.errors()[:5]]
        if not problems:
            return out, calls, []
        errors = list(inp.errors) + problems
    return None, calls, problems


def assign_ids(drafted: Drafted, previous_provenance: dict | None) -> None:
    """Keeps each proposed ID unless another topic owns it or it is used twice; otherwise the next free number."""
    owner = {rid: set(p["topic_ids"]) for rid, p in (previous_provenance or {}).get("requirements", {}).items()}
    proposed = [r.req_id for r in drafted.requirements]
    top = {pre: max([int(x.split("-")[1]) for x in [*owner, *proposed] if x.split("-")[0] == pre] or [0]) for pre in ("FR", "NFR")}
    used: set[str] = set()
    for topic_id, out in drafted.outputs.items():  # noqa: B007 - the requirement's own topics decide, not the call's
        fixed = []
        for r in out.requirements:
            rid = r.req_id
            if rid in used or (rid in owner and not owner[rid] & set(r.topic_ids)):
                pre = rid.split("-")[0]
                top[pre] += 1
                rid = f"{pre}-{top[pre]:02d}"
            used.add(rid)
            fixed.append(r if rid == r.req_id else r.model_copy(update={"req_id": rid}))
        drafted.outputs[topic_id] = out.model_copy(update={"requirements": fixed})


def draft_round(intake: s.Intake, src, *, config, gateway, objects, run_id: str | None, previous_provenance: dict | None = None,
                inputs: dict[str, s.DraftInput] | None = None) -> Drafted:
    """Drafts every topic that has results, or only the topics in `inputs` (a revision round, a rebuild, a fix pass)."""
    if inputs is None:
        inputs = {t.topic_id: draft_input(t, intake, src, config) for t in intake.topics if t.task_results}
    drafted = Drafted()
    for topic_id, inp in inputs.items():
        members = [x.part_id for x in inp.topic.members] if inp.topic else []
        policies = sorted({src.parts[p].model_policy for p in members if p in src.parts})
        with tracing.span("consolidation.requirement_drafter.topic", case_id=intake.case_id, run_id=run_id, round=intake.round) as span:
            out, calls, problems = draft_topic(inp, gateway=gateway, config=config, case_id=intake.case_id, run_id=run_id,
                                               part_policies=policies)
            span.set(count=len(out.requirements) if out else 0)
            if out is None:
                span.fail(ReasonCode.invalid_reply)
        drafted.calls += calls
        if out is None:
            drafted.not_drafted.append(topic_id)
            continue
        key = keys.reasoning(intake.case_id, intake.round, f"requirement_drafter-{topic_id}")
        objects.put(key, json.dumps(out.reasoning.model_dump(mode="json") if out.reasoning else None).encode(), write_once=False)
        drafted.outputs[topic_id] = out.model_copy(update={"reasoning_ref": key})
    assign_ids(drafted, previous_provenance)
    return drafted
