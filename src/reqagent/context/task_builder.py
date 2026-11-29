"""Task builder (context-layer-spec.md C6; plan Task 7.6). Rule-based: everything comes from the topics, the
configuration (the need catalogue and agent directory) and case memory. Every open need of every topic becomes its own
agent_task; a `confirmation` need, or a need no agent handles, becomes an open question for the reviewer instead (D2).

Evidence, ranked, up to the directory's `max_parts` (the rest listed by ID in more_evidence, plan GAP-024):
1. the part of the item the need came from;
2. the latest statement of the same speaker, when they said more than one thing about this need in the topic (the
   statement that holds when a speaker changed what they said), then both sides of every conflict in the topic;
3. member items with the same need and inputs, each preceded by its previous part as context when that is a member too;
4. member items that raise no need;
5. as context, the part behind the need this one waits for (`after`).
Near-identical parts are dropped. Quarantined parts and parts that may not reach a model are never evidence.
A task whose candidates go beyond the limit is returned as truncated, for the step record (GAP-024).

Every task carries policies[] (D14), maybe empty: the entries of the brief's policy index whose wording shares a term
of the product area's glossary with the topic's member quotes (POL-SEC-017's "blocked" and T4's "Block uploads"), full
text from the registry. The spec asks for policies "whose scope matches the task's topic and need", but a policy's
scope names only case types, product areas and regions, which every topic of the case shares; this rule reproduces the
spec's worked example (T4 gets POL-SEC-017; T7 and T9 get none)."""
import re
from datetime import datetime

from reqagent.context import schemas as s
from reqagent.context.extract_items import norm
from reqagent.core import messages as m

# ponytail: reply schemas per agent live here until the agent definitions (config/agents/, plan A.4) carry them
REPLY_SCHEMAS = {"live_system_verifier": "reqagent.agent.verdicts/1.0", "precedent": "reqagent.agent.verdicts/1.0",
                 "external_research": "reqagent.agent.term_meaning/1.0"}
SHORT = {"live_system_verifier": "live", "external_research": "research", "precedent": "past"}


def _previous(part_id: str) -> str | None:
    m_ = re.fullmatch(r"(.+_)(\d+)", part_id)
    return f"{m_.group(1)}{int(m_.group(2)) - 1:0{len(m_.group(2))}d}" if m_ and int(m_.group(2)) > 1 else None


def _speaker(item: s.PassOneItem, parts: dict) -> tuple | None:
    p = parts.get(item.part_ids[0]) if item.part_ids else None
    return (p.source, p.speaker.get("label")) if p and p.speaker else None


def _carried_over(topics: list[s.Topic], items: dict, brief: s.CaseBrief) -> dict:
    """Members of topics carried over from earlier cases are past data records, not items of this case. They become
    items here (the record's quote and its source parts, which are the earlier case's and so never evidence), so a need
    or a conflict on them works like any other."""
    sources = {r.record_id: r.source_part_ids for r in brief.history.approved_requirements} | \
              {q.get("record_id"): q.get("source_part_ids") or [] for q in brief.history.open_questions}
    return {x.item_id: s.PassOneItem(item_id=x.item_id, part_ids=sources.get(x.item_id) or [x.item_id], quote=x.quote, kind="context",
                                     need=None, inputs={}, confidence=1.0)
            for t in topics for x in t.members if x.item_id not in items} | items


def _evidence(topic: s.Topic, need: s.Need, items: dict, parts: dict, needs_by_id: dict) -> list[tuple[str, str]]:
    members = [items[x.item_id] for x in topic.members if x.item_id in items]
    member_parts = {p for i in members for p in i.part_ids}
    ranked: list[tuple[str, str]] = []
    texts: set[str] = set()

    def add(pid, role):
        p = parts.get(pid)
        if not p or p.quarantined or p.model_policy != "external_allowed" or pid in {r[0] for r in ranked}:
            return
        if (t := norm(p.text).lower()) and t in texts:
            return  # near-identical to a part already chosen
        texts.add(t)
        ranked.append((pid, role))

    for pid in items[need.from_item].part_ids:
        add(pid, "evidence")
    for i in [items[need.from_item]] + [items[x] for c in topic.conflicts for x in c.between if x in items]:
        said = [x for x in members if (who := _speaker(i, parts)) and _speaker(x, parts) == who
                and (x.need is None or (x.need, x.inputs) == (need.need, need.inputs))]
        if len(said) > 1:  # part IDs of one file sort in order of time
            for pid in max(said, key=lambda x: x.part_ids[0]).part_ids:
                add(pid, "evidence")
    for c in topic.conflicts:
        for i in c.between:
            for pid in items[i].part_ids if i in items else []:
                add(pid, "evidence")
    for i in members:
        if i.item_id != need.from_item and i.need == need.need and i.inputs == need.inputs:
            for pid in i.part_ids:
                if (prev := _previous(pid)) in member_parts:
                    add(prev, "context")
                add(pid, "evidence")
    for i in members:
        if i.need is None:
            for pid in i.part_ids:
                add(pid, "evidence")
    if need.after and (dep := needs_by_id.get(need.after)) and dep.from_item in items:
        for pid in items[dep.from_item].part_ids:
            add(pid, "context")
    return ranked


def _term(term: str) -> re.Pattern:
    return re.compile(r"\b" + re.escape(term), re.I)  # a prefix: "block" finds "blocked" and "blocking"


def _policies(topic: s.Topic, brief: s.CaseBrief, policies) -> list[m.TaskPolicy]:
    terms = [_term(t) for t in brief.known_terms.from_glossary]
    quotes = " ".join(x.quote for x in topic.members)
    out = []
    for entry in brief.policy_index:
        p = policies.get(entry.policy_id, entry.version)
        if any(t.search(f"{p.title} {p.statement}") and t.search(quotes) for t in terms):
            out.append(m.TaskPolicy(policy_id=p.policy_id, version=p.version, kind=p.kind, title=p.title, statement=p.statement,
                                    check=p.check.model_dump(exclude_none=True)))
    return out


def build_tasks(*, case_id: str, topics: list[s.Topic], items: dict, parts: dict, brief: s.CaseBrief, config, policies,
                taken_task_ids: set[str], dispatched: dict[str, str | None], dispatch_id: str, first_run: bool,
                now: datetime) -> tuple[s.DispatchRecord, list[m.AgentTask], list[str]]:
    """`dispatched` maps the need IDs earlier dispatches already handled to their task ID (None for an open question).
    Returns the dispatch record, the agent_task bodies, and the IDs of tasks whose evidence was truncated."""
    items = _carried_over(topics, items, brief)
    directory = {d.need: d for d in config.needs.directory}
    described = {n.need: n.description for n in config.needs.catalogue}
    needs_by_id = {n.need_id: n for t in topics for n in t.needs}
    todo = [(t, n) for t in topics for n in t.needs if n.need_id not in dispatched]
    task_ids, taken = dict(dispatched), set(taken_task_ids)
    for t, n in todo:  # allocate every ID first, so a need can wait for one listed after it
        agent = directory[n.need].handled_by if n.need in directory else None
        if agent:
            short = SHORT.get(agent, agent)
            used = [int(x.rsplit("-", 1)[1]) for x in taken if x.startswith(f"task-{case_id}-{short}-")]
            task_ids[n.need_id] = f"task-{case_id}-{short}-{max(used + [0]) + 1:04d}"
            taken.add(task_ids[n.need_id])
        else:
            task_ids[n.need_id] = None
    lines, questions, bodies, truncated = [], [], [], []
    for t, n in todo:
        item = items[n.from_item]
        trig = s.TriggeredBy(item_id=item.item_id, part_id=item.part_ids[0], quote=item.quote)
        why = described.get(n.need, n.need) + "."
        if task_ids[n.need_id] is None:
            questions.append(s.OpenQuestion(question_id=n.need_id, topic_id=t.topic_id, topic_label=t.label, triggered_by=trig, why=why))
            continue
        entry, task_id = directory[n.need], task_ids[n.need_id]
        for c in t.conflicts:
            if n.from_item in c.between:
                why += f" Two members disagree about it: {c.between[0]} and {c.between[1]}."
        depends_on = [task_ids[n.after]] if n.after and task_ids.get(n.after) else []
        if depends_on:
            why += f" Waits for {n.after}, which must be answered first."
        limit = (entry.evidence_limits or {}).get("max_parts", 4)
        ranked = _evidence(t, n, items, parts, needs_by_id)
        chosen, rest = ranked[:limit], [pid for pid, _ in ranked[limit:]]
        status = "waiting" if depends_on else "ready"
        if rest:
            truncated.append(task_id)
        bodies.append(m.AgentTask(
            task_id=task_id, dispatch_id=dispatch_id, topic_id=t.topic_id, depends_on=depends_on, need=n.need, agent=entry.handled_by,
            inputs=dict(n.inputs) | {"question": entry.question_template.format(**n.inputs)},
            evidence=[m.EvidencePart(part_id=pid, role=role, llm_content=parts[pid].llm_content) for pid, role in chosen],
            more_evidence={"count": len(rest), "part_ids": rest}, policies=_policies(t, brief, policies), tools=list(entry.tools),
            budget={"max_evidence_parts": limit}, reply_schema=REPLY_SCHEMAS[entry.handled_by]))
        lines.append(s.DispatchLine(task_id=task_id, topic_id=t.topic_id, need_id=n.need_id, topic_label=t.label, triggered_by=trig,
                                    need=n.need, inputs=n.inputs, why=why, agent=entry.handled_by,
                                    evidence_part_ids=[pid for pid, _ in chosen], depends_on=depends_on, status=status))
    summary = {"tasks": len(lines), "topics": len({x.topic_id for x in lines} | {q.topic_id for q in questions}),
               "agents": list(dict.fromkeys(x.agent for x in lines)), "ready": sum(x.status == "ready" for x in lines),
               "waiting": sum(x.status == "waiting" for x in lines), "open_questions": len(questions)}
    record = s.DispatchRecord(dispatch_id=dispatch_id, case_id=case_id, created_at=now, first_run=first_run,
                              l6_version=config.release, tasks=lines, open_questions=questions, summary=summary)
    return record, bodies, truncated
