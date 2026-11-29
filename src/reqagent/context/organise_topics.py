"""Organise topics, the Brain's second pass (context-layer-spec.md C5; plan Task 7.5). One model call per run (D8),
under the organise lock the layer holds. The code checks the spec lists, before anything is saved:
- per call (one repair): every item in exactly one topic or in noise_item_ids (still not: unplaced items become their
  own topics); every reasoning ref an item ID, and every topic, need and conflict names a reasoning step: a topic has at
  least one thought, a need a thought whose refs include its from_item, a conflict one whose refs include both items
  (still not: the step fails with invalid_reply);
- per topic (fixed and logged): a member's quote equals its item's quote, else the member is removed; a need is in the
  catalogue, comes from a member and copies its inputs, else it is removed; `resolved_by` names a member whose quote
  occurs in its part, else the status goes back to open; a topic resolved in the case keeps no need; conflicts name members only; `after` names an existing need
  and never forms a loop; in a revision round, only topics in scope (or the new topic) are kept (§7.3)."""
import re
from collections import Counter
from dataclasses import dataclass

from pydantic import ValidationError

from reqagent.context import brain
from reqagent.context import schemas as s
from reqagent.context.extract_items import StepFailed, occurs
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed


@dataclass
class Organised:
    topics: list[s.Topic]
    noise_item_ids: list[str]
    fixed: list[dict]  # {topic_id, check, detail}
    calls: int


def topic_number(topic_id: str) -> int:
    return int(m.group(1)) if (m := re.search(r"(\d+)$", topic_id)) else 0


def _call_errors(out: s.OrganiseOutput, items: list[s.PassOneItem], known_ids: set[str],
                 seeded: dict[str, s.Topic]) -> tuple[list[str], list[str]]:
    """(placement errors, other errors)."""
    place, errors = [], []
    placed = Counter(m.item_id for t in out.topics for m in t.members if t.topic_id not in seeded
                     or m.item_id not in {x.item_id for x in seeded[t.topic_id].members})
    placed.update(out.noise_item_ids)
    for i in items:
        if placed[i.item_id] != 1:
            place.append(f"item {i.item_id} must belong to exactly one topic or be listed in noise_item_ids (found {placed[i.item_id]})")
    for t in out.topics:
        if seeded.get(t.topic_id) == t:
            continue  # a seeded topic returned unchanged needs no new reasoning
        thoughts = t.reasoning_steps
        for th in thoughts:
            if bad := [r for r in th.refs if r not in known_ids]:
                errors.append(f"topic {t.topic_id} reasoning step {th.n}: refs {bad} are not item IDs")
        if not thoughts:
            errors.append(f"topic {t.topic_id} has no reasoning step")
        errors += [f"need {n.need_id} in {t.topic_id}: no reasoning step refers to its item {n.from_item}"
                   for n in t.needs if not any(n.from_item in th.refs for th in thoughts)]
        errors += [f"conflict {c.between} in {t.topic_id}: no reasoning step refers to both items"
                   for c in t.conflicts if not any(set(c.between) <= set(th.refs) for th in thoughts)]
    return place, errors


def _fix(out: s.OrganiseOutput, quotes: dict[str, str], item_inputs: dict[str, dict], texts: dict[str, list[str]],
         catalogue: set[str], log) -> list[s.Topic]:
    topics = []
    for t in out.topics:
        members = []
        for m in t.members:
            if quotes.get(m.item_id) != m.quote:
                log(t.topic_id, "member_quote", m.item_id)
            else:
                members.append(m)
        ids = {m.item_id for m in members}
        needs = []
        for n in t.needs:
            why = ("need" if n.need not in catalogue else
                   "need_from_item" if n.from_item not in ids else
                   "need_inputs" if n.from_item in item_inputs and n.inputs != item_inputs[n.from_item] else
                   "need_id" if n.need_id in {x.need_id for x in needs} else None)
            (log(t.topic_id, why, n.need_id) if why else needs.append(n))
        conflicts = [c for c in t.conflicts if set(c.between) <= ids]
        if len(conflicts) < len(t.conflicts):
            log(t.topic_id, "conflict", "a conflict names items that are not members")
        status, resolved = t.status, t.resolved_by
        if status == "resolved_in_case" and not (resolved and resolved.item_id in ids and occurs(resolved.quote, texts.get(resolved.item_id, []))):
            log(t.topic_id, "resolved_by", "resolved_by is not a member whose quote occurs in its part")
            status, resolved = "open", None
        if status == "resolved_in_case" and needs:  # the case answers it: no need is left open, so no task
            log(t.topic_id, "resolved_need", [n.need_id for n in needs])
            needs = []
        topics.append(t.model_copy(update={"members": members, "needs": needs, "conflicts": conflicts, "status": status,
                                           "resolved_by": resolved}))
    return topics


def _fix_after(topics: list[s.Topic], existing_need_ids: set[str], log) -> list[s.Topic]:
    after = {n.need_id: n.after for t in topics for n in t.needs}
    known = set(after) | existing_need_ids
    bad = {nid for nid, a in after.items() if a and a not in known}
    after |= dict.fromkeys(bad)
    for nid in after:
        cur, seen = nid, set()
        while cur in after and cur not in seen:
            seen.add(cur)
            cur = after[cur]
        if cur == nid:  # the links lead back to this need: break the loop here, keep the other links
            bad.add(nid)
            after[nid] = None
    out = []
    for t in topics:
        if any(n.need_id in bad for n in t.needs):
            log(t.topic_id, "after", "after names no existing need, or the links form a loop")
        out.append(t.model_copy(update={"needs": [n.model_copy(update={"after": None}) if n.need_id in bad else n for n in t.needs]}))
    return out


def organise(items: list[s.PassOneItem], *, seeded: list[s.Topic], case_items: list[s.PassOneItem], parts: dict, brief: s.CaseBrief,
             config, gateway, case_id: str, run_id: str, scope: set[str] | None = None, new_topic: bool = False,
             existing_need_ids: set[str] = frozenset(), taken_topic_ids: set[str] = frozenset()) -> Organised:
    if not items:  # nothing new to organise (every part excluded, or no item survived the checks): no model call
        return Organised(topics=[], noise_item_ids=[], fixed=[], calls=0)
    module, _ = brain.module(config, "organise_topics")
    seeded_by_id = {t.topic_id: t for t in seeded}
    all_items = {i.item_id: i for i in case_items + items}
    quotes = {m.item_id: m.quote for t in seeded for m in t.members} | {i.item_id: i.quote for i in all_items.values()}
    item_inputs = {i.item_id: i.inputs for i in all_items.values()}
    texts = {i.item_id: [parts[p].text or "" for p in i.part_ids if p in parts] for i in all_items.values()}
    catalogue = {n.need for n in config.needs.catalogue}
    base = {"case_brief": brief.model_dump(mode="json"), "need_catalogue": [n.model_dump() for n in config.needs.catalogue],
            "seeded_topics": [t.model_dump(mode="json") for t in seeded],
            "items": [s.ItemSummary(**i.model_dump(include={"item_id", "quote", "kind", "need", "inputs"})).model_dump() for i in items]}
    policies = sorted({parts[p].model_policy for i in items for p in i.part_ids if p in parts})
    errors: list[str] = []
    for calls in (1, 2):  # the first call, then one repair carrying the errors
        out, place = None, []
        try:
            raw = gateway.run(module, base | {"errors": errors}, step="organise_topics", case_id=case_id, run_id=run_id,
                              part_policies=policies)
            out = s.OrganiseOutput(**raw)
            place, fatal = _call_errors(out, items, set(quotes), seeded_by_id)
        except ModelCallFailed as e:
            if e.reason != ReasonCode.invalid_reply:
                raise
            fatal = [f"the answer did not parse: {e.detail}"]
        except ValidationError as e:
            fatal = [f"the answer does not fit the output schema: {str(e).splitlines()[0]}"]
        if not place and not fatal:
            break
        errors = fatal + place
    if fatal:  # unplaced items are not fatal: they become their own topics below
        raise StepFailed(ReasonCode.invalid_reply, "; ".join(fatal), "organise_topics")
    fixed: list[dict] = []
    log = lambda tid, check, detail: fixed.append({"topic_id": tid, "check": check, "detail": detail})  # noqa: E731
    topics = _fix(out, quotes, item_inputs, texts, catalogue, log)
    if scope is not None:
        allowed = lambda t: t.topic_id in scope or (new_topic and t.topic_id not in taken_topic_ids)  # noqa: E731
        for t in topics:
            if not allowed(t):
                log(t.topic_id, "out_of_scope", "a revision may change only the topics in scope")
        topics = [t for t in topics if allowed(t)]
    seen: set[str] = set()
    for n, t in enumerate(topics):  # an item still in two topics stays in the first
        dup = [m for m in t.members if m.item_id in seen and m.item_id in {i.item_id for i in items}]
        if dup:
            log(t.topic_id, "item_twice", [m.item_id for m in dup])
            topics[n] = t.model_copy(update={"members": [m for m in t.members if m not in dup]})
        seen |= {m.item_id for m in topics[n].members}
    if scope is None or new_topic:
        taken = {t.topic_id for t in topics + seeded} | set(taken_topic_ids)
        topics += _own_topics([i for i in items if i.item_id not in seen | set(out.noise_item_ids)], taken, log)
    topics = _fix_after(topics, set(existing_need_ids), log)
    return Organised(topics=sorted(topics, key=lambda t: topic_number(t.topic_id)), noise_item_ids=out.noise_item_ids,
                     fixed=fixed, calls=calls)


def _own_topics(unplaced: list[s.PassOneItem], taken: set[str], log) -> list[s.Topic]:
    """After the retry, each unplaced item becomes its own topic, named by its quote and keeping its need."""
    start = max([topic_number(t) for t in taken] + [0]) + 1
    out = []
    for n, i in enumerate(unplaced, start=start):
        tid = f"T{n}"
        needs = [s.Need(need_id=f"{tid}-n1", need=i.need, inputs=i.inputs, from_item=i.item_id)] if i.need else []
        out.append(s.Topic(topic_id=tid, label=i.quote, members=[s.Member(item_id=i.item_id, quote=i.quote)], needs=needs,
                           status="open", confidence=i.confidence))
        log(tid, "unplaced_item", i.item_id)
    return out
