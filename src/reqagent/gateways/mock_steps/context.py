"""Mock answers for the context layer's Brain (extract_items, organise_topics). Rule-based and built from the call's own
inputs only: the window's parts and their signals, the configured kinds and need catalogue, the items and seeded topics.

extract_items: each part becomes at most one item. Its quote is a sentence copied from the part (the one holding the
need's value, else the one a kind keyword picks, else the first); its kind comes from a keyword map on that sentence; its
need from the part's signals (an ID, an unknown term, a past reference), or `confirmation` for an either/or question.
A part whose text suggests nothing is `context` and gives no item, except a reviewer's comment, which is always a need.

organise_topics: items with the same need and inputs share a topic (a seeded topic first); items with no need join the
topic whose quotes share the most words with theirs, else get their own. A claim and a negated or narrowed claim about the
same input are listed as a conflict (a simple polarity rule, marked as the mock's in its note)."""
import re

from reqagent.gateways.mock_model import MOCKS
from reqagent.gateways.mock_steps._text import is_question, parts, sentences, words

ID = re.compile(r"\b[A-Z][A-Z0-9]+-\d+\b")
REQ_ID = re.compile(r"^N?FR-\d+$")  # requirement IDs, not records in a live system
WHEN = re.compile(r"\b(?:last|previous|this|next) (?:quarter|month|week|year)\b|\b\d{4}-\d{2}-\d{2}\b", re.I)
KINDS = [("question", re.compile(r"\?\s*$")),
         ("decision", re.compile(r"\b(agreed|decided|approved)\b", re.I)),
         ("commitment", re.compile(r"\b(I'll|I will|we'll|we will)\b", re.I)),
         ("constraint", re.compile(r"\b(only|never|at most|no more than|not allowed)\b", re.I)),
         ("need", re.compile(r"\b(must|needs?|require\w*|have to|can't|cannot|block\w*)\b", re.I))]
NEGATED = re.compile(r"\b(not|never|no|only)\b|n't", re.I)


def _kind(sentence: str, allowed: list[str]) -> str | None:
    return next((k for k, rx in KINDS if k in allowed and rx.search(sentence)), None)


def _need(text: str, signals, catalogue: dict) -> tuple[str, str] | None:
    """(need, value) from the part's signals, or a ticket-like ID in its text; None when nothing is missing."""
    hints: dict[str, list[str]] = {}
    for s in signals:
        hints.setdefault(s.type, []).append(s.value)
    ids = [i for i in hints.get("entity_id", []) + ID.findall(text) if not REQ_ID.match(i)]
    if ids and "system_state" in catalogue:
        return "system_state", ids[0]
    if hints.get("unknown_term") and "unknown_term" in catalogue:
        return "unknown_term", hints["unknown_term"][0]
    if hints.get("past_reference") and "prior_decision" in catalogue:
        when = WHEN.search(text)
        return "prior_decision", when.group(0) if when else hints["past_reference"][0]
    return None


def extract_items(inp: dict) -> dict:
    window, kinds = inp["window"], inp["kinds"]
    catalogue = {n.need: n.copied_inputs for n in inp["need_catalogue"]}
    results, items, steps = [], [], []
    for bp in window.parts:
        shown = next(iter(parts("\n".join(c.get("text", "") for c in bp.llm_content if c.get("type") == "text"))), None)
        text = shown["text"] if shown else ""
        found = _need(text, bp.signals, catalogue) if text and not text.startswith("[") else None
        quote = next((s for s in sentences(text) if found and found[1] in s), None) or \
            next((s for s in sentences(text) if _kind(s, kinds)), None) or next(iter(sentences(text)), "")
        kind = _kind(quote, kinds) or ("need" if shown and shown["kind"] == "review_comment" else "context")
        need, value = found or (None, None)
        if need is None and kind == "question" and " or " in quote and "confirmation" in catalogue:
            need = "confirmation"  # an either/or choice only a person can make
        if not quote or text.startswith("[") or kind in ("context", "noise"):  # a withheld or unparsed part says nothing
            results.append({"part_id": bp.part_id, "kind": "context" if text else "noise", "item_ids": []})
            continue
        item_id = f"{window.window_id}-i{len(items) + 1:02d}"
        item = {"item_id": item_id, "part_ids": [bp.part_id], "quote": quote, "kind": kind, "need": need,
                "inputs": dict.fromkeys(catalogue.get(need, []), value), "confidence": 0.9 if need else 0.7, "reasoning_steps": []}
        if need:
            n = len(steps) + 1
            why = f'"{value}" in the part raises a {need} need.' if value else "Only a person can make this either/or choice."
            steps.append({"n": n, "thought": why, "refs": [bp.part_id]})
            item["reasoning_steps"] = [n]
        items.append(item)
        results.append({"part_id": bp.part_id, "kind": kind, "item_ids": [item_id]})
    return {"reasoning": {"steps": steps, "conclusion": f"{len(steps)} of {len(items)} items raise a need (mock model rules)."},
            "part_results": results, "items": items}


def _number(topic_id: str) -> int:
    m = re.search(r"(\d+)$", topic_id)
    return int(m.group(1)) if m else 0


def organise_topics(inp: dict) -> dict:
    seeded = [t.model_dump(mode="json") for t in inp["seeded_topics"]]
    topics = {t["topic_id"]: t for t in seeded}
    added: dict[str, list] = {}  # topic_id -> the items placed in it now
    keys: dict[tuple, str] = {}  # (need, inputs) -> topic_id
    for t in seeded:
        for n in t["needs"]:
            keys.setdefault((n["need"], tuple(sorted(n["inputs"].items()))), t["topic_id"])
    top = max([_number(t) for t in topics] + [0])

    def new_topic(label: str) -> str:
        nonlocal top
        top += 1
        tid = f"T{top}"
        topics[tid] = {"topic_id": tid, "label": label, "members": [], "needs": [], "conflicts": [], "status": "open",
                       "resolved_by": None, "confidence": 0.8, "reasoning_steps": []}
        return tid

    items = [i for i in inp["items"] if i.kind != "noise"]
    for i in [i for i in items if i.need] + [i for i in items if not i.need]:  # items with a need decide the topics
        key = (i.need, tuple(sorted(i.inputs.items())))
        if i.need and i.inputs:
            tid = keys.get(key) or keys.setdefault(key, new_topic(", ".join(i.inputs.values())))
        elif i.need:
            tid = new_topic(" ".join(i.quote.split()[:6]))
        else:
            mine = words(i.quote)
            score = {t: len(mine & words(" ".join(m["quote"] for m in topics[t]["members"]))) for t in topics}
            best = max(score, key=lambda t: score[t], default=None)
            tid = best if best and score[best] >= 2 else new_topic(" ".join(i.quote.split()[:6]))
        topics[tid]["members"].append({"item_id": i.item_id, "quote": i.quote})
        added.setdefault(tid, []).append(i)

    n = max([s["n"] for t in seeded for s in t["reasoning_steps"]] + [0])
    for tid, mine in added.items():
        t = topics[tid]
        n += 1
        t["reasoning_steps"].append({"n": n, "thought": "These items are about the same subject (mock rule: same need and "
                                     "inputs, or shared words).", "refs": [i.item_id for i in mine]})
        have = {(x["need"], tuple(sorted(x["inputs"].items()))) for x in t["needs"] if x["from_item"] in {i.item_id for i in mine}}
        for i in mine:
            key = (i.need, tuple(sorted(i.inputs.items())))
            if i.need and key not in have:
                have.add(key)
                k = max([_number(x["need_id"]) for x in t["needs"]] + [0]) + 1
                t["needs"].append({"need_id": f"{tid}-n{k}", "need": i.need, "inputs": dict(i.inputs), "from_item": i.item_id, "after": None})
        claims = [i for i in mine if i.need and not is_question(i.quote)]
        pair = next(((a, b) for a in claims for b in claims if a.inputs == b.inputs and a.need == b.need
                     and not NEGATED.search(a.quote) and NEGATED.search(b.quote)), None)
        if pair and not t["conflicts"]:
            t["conflicts"].append({"between": [pair[0].item_id, pair[1].item_id],
                                   "note": "Mock rule: one statement negates or narrows what the other states."})
        for x in t["needs"]:  # every need and conflict names a thought, also those a seeded topic had before
            if not any(x["from_item"] in s["refs"] for s in t["reasoning_steps"]):
                n += 1
                t["reasoning_steps"].append({"n": n, "thought": f"Item {x['from_item']} raises a {x['need']} need.", "refs": [x["from_item"]]})
        for c in t["conflicts"]:
            if not any(set(c["between"]) <= set(s["refs"]) for s in t["reasoning_steps"]):
                n += 1
                t["reasoning_steps"].append({"n": n, "thought": "These two items disagree.", "refs": list(c["between"])})
    return {"topics": sorted(topics.values(), key=lambda t: _number(t["topic_id"])), "noise_item_ids": [i.item_id for i in inp["items"] if i.kind == "noise"]}


MOCKS["extract_items"] = extract_items
MOCKS["organise_topics"] = organise_topics
