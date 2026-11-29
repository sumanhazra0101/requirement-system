"""External Research Agent (multi-agent-layer-spec.md §6.3; plan Task 9.5): what an unknown term means, or whether a
claim about something outside the company holds, from allow-listed public sources only. Plan S1-S7 in
config/agents/external_research.yaml; it finishes early when the case itself defines the term."""
from reqagent.agents.base import Agent, ReplyInputs
from reqagent.agents.definitions import load_definition
from reqagent.agents.schemas import FailedCheck


class ExternalResearchAgent(Agent):
    def definition(self):
        return load_definition("external_research")

    def build_reply(self, r: ReplyInputs) -> dict:
        draft = r.output("S5") or {}
        pages = {p["source_id"]: p for p in (r.output("S4") or {}).get("pages", [])}
        hits = {h["doc_id"]: h for h in (r.output("S1") or {}).get("results", [])}
        own = set(r.evidence_ids())
        sources, cited = [], {}
        for s in draft.get("sentences", []):
            if s["source_id"] in pages and s.get("block_id"):
                sid, page = f"{s['source_id']}-{s['block_id']}", pages[s["source_id"]]
                src = {"source_id": sid, "kind": "public_page", "ref": f"{page['url']}#{s['block_id']}",
                       "retrieved_at": page["fetched_at"], "quote": s["quote"]}
            elif s["source_id"] in hits and s["source_id"] not in own:
                sid, hit = s["source_id"], hits[s["source_id"]]
                src = {"source_id": sid, "kind": "evidence_part", "ref": hit["ref"], "quote": s["quote"]}
            else:
                continue  # the task's own evidence is cited by its verdict already
            cited.setdefault(s["source_id"], []).append(sid)
            if sid not in {x["source_id"] for x in sources}:
                sources.append(src)
        verdicts = [{"part_id": v["part_id"], "verdict": v["verdict"], "reason": v["reason"],
                     "source_ids": [b for sid in v.get("source_ids", []) for b in cited.get(sid, [sid])][:1] or []}
                    for v in draft.get("verdicts", [])] or \
            [{"part_id": p, "verdict": "does_not_address", "reason": "No allow-listed source explains the term.", "source_ids": []}
             for p in r.evidence_ids()]
        meaning = draft.get("meaning")
        return {"status": "answered" if meaning else "not_found",
                "answer": {"term": r.wc.inputs.get("term") or r.wc.inputs.get("subject"), "meaning": meaning,
                           "meaning_in_this_case": draft.get("meaning_in_this_case")},
                "verdicts": verdicts, "sources": sources, "policy_results": (r.output("S7") or {}).get("results", [])}

    def extra_checks(self, draft, r: ReplyInputs):
        cited = r.output("S6")
        if cited and not cited["passed"]:  # S6: a sentence whose quote isn't in its source goes back once through M5
            return [FailedCheck(check="citations_verbatim", detail=f"quotes not found: {cited['failed']}")]
        return []
