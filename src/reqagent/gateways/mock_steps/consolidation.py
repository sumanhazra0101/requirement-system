"""Mock answers for the consolidation layer's model steps (draft_requirements, critique_requirements).

draft_requirements: one requirement per topic. Its statement is a member's quote word for word (the first that isn't a
question; a question is stated as one to answer); its rationale cites every member as an evidence step, every source of
every result as a finding step (a result with no sources by its summary verdict, through `search_record`), and every
reviewer decision. It keeps a previous requirement's ID, else FR-<topic number>. No fields, criticality or acceptance
criteria: the mock states nothing a source doesn't.
critique_requirements: an `ambiguity` finding for each term of the configured vague-terms list a requirement uses."""
import functools
import re

import yaml

from reqagent.core.schema_registry import ROOT
from reqagent.gateways.mock_model import MOCKS
from reqagent.gateways.mock_steps._text import is_question, sentences


def draft_requirements(inp: dict) -> dict:
    d = inp["draft_input"]
    topic_id = d.topic.topic_id if d.topic else d.topic_id
    members = d.topic.members if d.topic else []
    rationale, thoughts = [], []

    def step(kind: str, text: str, ref: str, **source):
        n = len(rationale) + 1
        rationale.append({"n": n, "type": kind, "text": text, "source": source})
        thoughts.append({"n": n, "thought": text, "refs": [ref]})

    for x in members:
        step("evidence", "The case says this.", x.part_id, part_id=x.part_id, quote=x.quote)
    for task_id, res in d.results.items():
        for src in res.sources:
            step("finding", f"{task_id} found this.", f"{task_id}:{src.source_id}", task_id=task_id, source_id=src.source_id, quote=src.quote)
        if not res.sources and res.summary_verdict:
            step("finding", f"{task_id} found no source.", f"{task_id}:search_record", task_id=task_id, source_id="search_record",
                 quote=res.summary_verdict)
    for dec in d.decisions:
        step("decision", "The reviewer decided this.", dec.feedback_id, feedback_id=dec.feedback_id, quote=dec.comment)
    said = next((x.quote for x in members if not is_question(x.quote)), None)
    asked = next((x.quote for x in members), None)
    statement = said or (f"Answer the customer's question: {asked}" if asked else
                         next((s for dec in d.decisions for s in sentences(dec.comment)), None))
    if not statement or not rationale:
        return {"reasoning": {"steps": thoughts, "conclusion": "Nothing to state (mock model)."}, "requirements": [], "context_notes": []}
    kind = "functional" if "functional" in d.requirement_types else d.requirement_types[0]
    number = int(m.group(1)) if (m := re.search(r"(\d+)$", topic_id)) else 1
    req_id = d.previous[0].req_id if d.previous else f"{'NFR' if kind == 'non_functional' else 'FR'}-{max(number, 1):02d}"
    requirement = {"req_id": req_id, "topic_ids": [topic_id], "type": kind, "statement": statement, "fields": {},
                   "acceptance_criteria": [], "rationale": rationale, "reasoning_steps": [t["n"] for t in thoughts]}
    return {"reasoning": {"steps": thoughts, "conclusion": f"{req_id} rests on {len(rationale)} cited steps (mock model)."},
            "requirements": [requirement], "context_notes": []}


@functools.cache
def vague_terms() -> list[str]:
    return yaml.safe_load((ROOT / "config" / "vague_terms.yaml").read_text())["terms"]


def critique_requirements(inp: dict) -> dict:
    thoughts, findings = [], []
    for n, r in enumerate(inp["requirements"], start=1):
        text = " ".join([r.statement, *r.acceptance_criteria])
        found = [t for t in vague_terms() if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", text, re.I)]
        thoughts.append({"n": n, "thought": f"{r.req_id} checked against the vague-terms list (mock model).", "refs": [r.req_id]})
        findings += [{"check": "ambiguity", "req_id": r.req_id, "severity": "minor", "fixable": False, "reasoning_steps": [n],
                      "note": f'{r.req_id} says "{t}", which two engineers could read differently (mock model: vague-terms list).'}
                     for t in found]
    return {"reasoning": {"steps": thoughts, "conclusion": f"{len(findings)} ambiguity findings (mock model)."}, "findings": findings}


MOCKS["draft_requirements"] = draft_requirements
MOCKS["critique_requirements"] = critique_requirements
