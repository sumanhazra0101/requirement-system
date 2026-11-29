"""Extract items, the Brain's first pass (context-layer-spec.md C4; plan Task 7.4). One model call per window through
the model gateway, then the code checks the spec lists, before anything is saved:
- per item (the item is dropped and logged): kind in the configured list; need in the catalogue or null; part IDs among
  the window's own parts; the quote word for word in one of its parts; the copied inputs are the need's, word for word;
- per call (one repair, then the step fails with invalid_reply, plan D10): every own part once in part_results; every
  reasoning ref a part of the window; quoted words in a thought found in its refs; every item that raises a need names
  a reasoning step about its own part; and the answer parses.
Below the confidence threshold an item with no need gets `confirmation`, so uncertainty reaches a person (§5). An item
whose ID another window or round of the case already uses gets a new one (`<id>-2`), so items never overwrite each other."""
import re
from collections import Counter
from itertools import count
from dataclasses import dataclass

from pydantic import ValidationError

from reqagent.context import brain
from reqagent.context import schemas as s
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed

QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”')


class StepFailed(Exception):
    """A context step that cannot go on: its reason code, what went wrong, and the step (the checkpoint's next step)."""

    def __init__(self, reason: ReasonCode, detail: str, step: str):
        super().__init__(f"{step}: {reason}: {detail}")
        self.reason, self.detail, self.step = reason, detail, step


def norm(text: str | None) -> str:
    return " ".join((text or "").split())


def occurs(words: str, texts) -> bool:
    """Word for word (only runs of white space are treated as one space)."""
    w = norm(words)
    return bool(w) and any(w in norm(t) for t in texts)


def quoted(thought: str) -> list[str]:
    return [a or b for a, b in QUOTED.findall(thought)]


@dataclass
class Extracted:
    items: list[s.PassOneItem]
    reasoning: s.Reasoning | None
    dropped: list[dict]  # items the checks dropped: {item_id, check}
    changed: list[dict]  # items the code changed: {item_id, check}
    not_addressed: list[str]  # parts that had to produce an item and did not (revision rounds)
    calls: int


def check_items(out: s.ExtractOutput, own: list[str], texts: dict[str, str], config) -> tuple[list[s.PassOneItem], list[dict]]:
    catalogue = {n.need: n.copied_inputs for n in config.needs.catalogue}
    kept, dropped, seen = [], [], set()
    for i in out.items:
        sources = [texts[p] for p in i.part_ids if p in texts]
        why = ("item_id" if i.item_id in seen else
               "kind" if i.kind not in config.playbook.kinds else
               "need" if i.need is not None and i.need not in catalogue else
               "part_ids" if not i.part_ids or not set(i.part_ids) <= set(own) else
               "quote" if not occurs(i.quote, sources) else
               "inputs" if set(i.inputs) != set(catalogue.get(i.need, [])) or not all(occurs(v, sources) for v in i.inputs.values())
               else None)
        seen.add(i.item_id)
        (dropped.append({"item_id": i.item_id, "check": why}) if why else kept.append(i))
    return kept, dropped


def call_errors(out: s.ExtractOutput, kept: list[s.PassOneItem], window: s.Window, texts: dict[str, str]) -> list[str]:
    errors = []
    counts = Counter(r.part_id for r in out.part_results)
    if wrong := [p for p in window.part_ids if counts[p] != 1] + [p for p in counts if p not in window.part_ids]:
        errors.append(f"coverage: every own part of the window appears once in part_results; not so for {wrong}")
    steps = out.reasoning.steps if out.reasoning else []
    thoughts = {t.n: t for t in steps}
    for t in steps:
        if bad := [r for r in t.refs if r not in texts]:
            errors.append(f"reasoning step {t.n}: refs {bad} are not parts of the window")
        for q in quoted(t.thought):
            if not occurs(q, [texts.get(r, "") for r in t.refs]):
                errors.append(f"reasoning step {t.n}: the quoted words {q!r} are not in its refs")
    for i in kept:
        if i.need and not any(n in thoughts and set(thoughts[n].refs) & set(i.part_ids) for n in i.reasoning_steps):
            errors.append(f"item {i.item_id} raises a need but names no reasoning step about its own part")
    return errors


def drop_bad_reasoning(out: s.ExtractOutput, kept: list[s.PassOneItem], texts: dict[str, str]):
    """After the repair: remove the reasoning steps that still fail their checks, and the need of any item left without
    a step about its own part (it keeps its quote, so the requirement stays). Returns (out, kept, changed)."""
    steps = out.reasoning.steps if out.reasoning else []
    good = [t for t in steps if all(r in texts for r in t.refs)
            and all(occurs(q, [texts.get(r, "") for r in t.refs]) for q in quoted(t.thought))]
    if out.reasoning:
        out = out.model_copy(update={"reasoning": out.reasoning.model_copy(update={"steps": good})})
    thoughts, items, changed = {t.n: t for t in good}, [], []
    for i in kept:
        steps_kept = [n for n in i.reasoning_steps if n in thoughts]
        if i.need and not any(set(thoughts[n].refs) & set(i.part_ids) for n in steps_kept):
            i = i.model_copy(update={"need": None, "inputs": {}, "reasoning_steps": []})
            changed.append({"item_id": i.item_id, "check": "need_without_reasoning"})
        else:
            i = i.model_copy(update={"reasoning_steps": steps_kept})
        items.append(i)
    return out, items, changed


def extract_window(window: s.Window, *, signals: list[s.Signal], parts: dict, brief: s.CaseBrief, config, gateway,
                   case_id: str, run_id: str, must_produce=(), taken_item_ids=()) -> Extracted:
    module, _ = brain.module(config, "extract_items")
    hints: dict[str, list[s.PartSignal]] = {}
    for sig in signals:
        hints.setdefault(sig.part_id, []).append(s.PartSignal(type=sig.type, value=sig.value))
    context_ids = window.context_part_ids or []

    def brain_part(pid):
        return s.BrainPart(part_id=pid, signals=hints.get(pid, []), llm_content=parts[pid].llm_content)

    bw = s.BrainWindow(window_id=window.window_id, file=window.file, context_parts=[brain_part(p) for p in context_ids],
                       parts=[brain_part(p) for p in window.part_ids])
    base = {"case_brief": brief.model_dump(mode="json"), "kinds": config.playbook.kinds,
            "need_catalogue": [n.model_dump() for n in config.needs.catalogue], "window": bw.model_dump(mode="json")}
    texts = {p: parts[p].text or "" for p in window.part_ids + context_ids}
    policies = [parts[p].model_policy for p in window.part_ids + context_ids]
    errors: list[str] = []
    cut: list[dict] = []
    for calls in (1, 2):  # the first call, then one repair carrying the errors
        out, kept, dropped, missing = None, [], [], []
        try:
            raw = gateway.run(module, base | {"errors": errors}, step="extract_items", case_id=case_id, run_id=run_id,
                              part_policies=policies)
            out = s.ExtractOutput(window_id=window.window_id, **raw)
        except ModelCallFailed as e:
            if e.reason != ReasonCode.invalid_reply:
                raise
            fatal = [f"the answer did not parse: {e.detail}"]
        except ValidationError as e:
            fatal = [f"the answer does not fit the output schema: {str(e).splitlines()[0]}"]
        else:
            kept, dropped = check_items(out, window.part_ids, texts, config)
            fatal = call_errors(out, kept, window, texts)
            if fatal and calls == 2:  # still wrong after the repair: lose the bad reasoning, not the window
                out, kept, cut = drop_bad_reasoning(out, kept, texts)
                fatal = call_errors(out, kept, window, texts)
            missing = [p for p in must_produce if p not in {q for i in kept for q in i.part_ids}]
        if not fatal and not missing:
            break
        errors = fatal + [f"part {p} produced no item: return at least one item for it, or explain why in a reasoning step"
                          for p in missing]
    if fatal:
        raise StepFailed(ReasonCode.invalid_reply, "; ".join(fatal), f"extract_items:{window.window_id}")
    threshold, changed = config.playbook.settings.confidence_threshold, list(cut)
    for n, i in enumerate(kept):
        if i.need is None and i.kind not in ("context", "noise") and i.confidence < threshold:
            kept[n] = i.model_copy(update={"need": "confirmation"})
            changed.append({"item_id": i.item_id, "check": "low_confidence"})
    taken = set(taken_item_ids)
    for n, i in enumerate(kept):
        if i.item_id in taken:
            new = next(x for k in count(2) if (x := f"{i.item_id}-{k}") not in taken)
            kept[n] = i.model_copy(update={"item_id": new})
            changed.append({"item_id": i.item_id, "check": "item_id_taken", "renamed_to": new})
        taken.add(kept[n].item_id)
    return Extracted(items=kept, reasoning=out.reasoning, dropped=dropped, changed=changed, not_addressed=missing, calls=calls)
