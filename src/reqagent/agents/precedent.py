"""Precedent Agent (multi-agent-layer-spec.md §6.1; plan Task 9.3): earlier decisions and approved requirements that a
statement refers to, and whether they match. Plan S1-S5 in config/agents/precedent.yaml, with S3b searching the product
knowledge base when the task carries knowledge.search; a matched knowledge chunk is cited as a knowledge_chunk."""
from reqagent.agents.base import Agent, ReplyInputs
from reqagent.agents.definitions import load_definition


class PrecedentAgent(Agent):
    def definition(self):
        return load_definition("precedent")

    def build_reply(self, r: ReplyInputs) -> dict:
        judged = r.output("S4")
        if judged is None:  # no candidates: S4 skipped (reply_map: no_record, does_not_address for every part)
            judged = {"matches": [], "summary_verdict": "no_record",
                      "verdicts": [{"part_id": p, "verdict": "does_not_address", "source_ids": [],
                                    "reason": "No earlier decision was found, so the statement can't be confirmed or contradicted."}
                                   for p in r.evidence_ids()]}
        hits = {h["doc_id"]: h for s in ("S2", "S3", "S3b") for h in (r.output(s) or {}).get("results", [])}
        kinds = {"part": "evidence_part", "chunk": "knowledge_chunk"}
        sources = [{"source_id": mt["doc_id"], "kind": kinds.get(hits.get(mt["doc_id"], {}).get("source_kind"), "past_record"),
                    "ref": hits.get(mt["doc_id"], {}).get("ref", mt["doc_id"]), "quote": mt["quote"],
                    "retrieved_at": r.steps["S2"].finished_at.isoformat()} for mt in judged["matches"]]
        summary = judged["summary_verdict"]
        reply = {"status": {"no_record": "not_found", "conflicting": "needs_human"}.get(summary, "answered"),
                 "answer": {"matched_records": judged["matches"], "summary_verdict": summary},
                 "verdicts": [{k: v[k] for k in ("part_id", "verdict", "reason", "source_ids", "reasoning_steps") if k in v}
                              for v in judged["verdicts"]],
                 "sources": sources, "policy_results": (r.output("S5") or {}).get("results", [])}
        if summary == "conflicting":  # an agent never asks a person: the question goes to the reviewer (D22)
            reply["question"] = "Earlier decisions found for this statement disagree with each other. Which one applies to this case?"
        return reply
