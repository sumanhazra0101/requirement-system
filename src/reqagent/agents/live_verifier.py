"""Live System Verifier (multi-agent-layer-spec.md §6.2; plan Task 9.4): reads the current state of a record in a live
system and checks each evidence statement against it. Plan S1-S3 in config/agents/live_system_verifier.yaml."""
from reqagent.agents.base import Agent, ReplyInputs
from reqagent.agents.definitions import load_definition


class LiveSystemVerifierAgent(Agent):
    def definition(self):
        return load_definition("live_system_verifier")

    def build_reply(self, r: ReplyInputs) -> dict:
        read, checked = r.output("S1"), r.output("S2")
        entity = r.wc.inputs.get("entity_id")
        rules = (r.output("S3") or {}).get("results", [])
        if read and read.get("not_permitted"):  # the customer account may not see this project: answered, shown to the reviewer
            return {"status": "answered", "answer": {"entity_id": entity, "summary_verdict": "not_permitted"},
                    "verdicts": [{"part_id": p, "verdict": "does_not_address", "source_ids": [],
                                  "reason": f"{entity} is not visible to this customer account, so it was not read."}
                                 for p in r.evidence_ids()],
                    "policy_results": rules}
        if not read or read.get("record") is None:  # not a failure: S2 skipped, record_not_found, answered (§6.2)
            return {"status": "answered", "answer": {"entity_id": entity, "summary_verdict": "record_not_found"},
                    "verdicts": [{"part_id": p, "verdict": "does_not_address", "source_ids": [],
                                  "reason": f"{entity} does not exist in the live system."} for p in r.evidence_ids()],
                    "policy_results": rules}
        rec = read["record"]
        sources, by_quote = [], {}
        for q in checked["quotes"]:
            sid = f"src-{len(sources) + 1}"
            by_quote[(q["field"], q["quote"])] = sid
            sources.append({"source_id": sid, "kind": "live_record", "ref": f"{q['source']}#{q['field']}",
                            "retrieved_at": read["read_at"], "quote": q["quote"]})
        verdicts = [{"part_id": v["part_id"], "verdict": v["verdict"], "reason": v["reason"],
                     "source_ids": [by_quote[(v["record_field"], v["quote"])]] if v["quote"] else [],
                     "reasoning_steps": v["reasoning_steps"]} for v in checked["verdicts"]]
        summary = "contradicted" if any(v["verdict"] == "contradicts" for v in verdicts) else "consistent"
        return {"status": "answered",
                "answer": {"entity_id": rec["entity_id"], "system": rec["system"], "snapshot_key": read["snapshot_key"],
                           "read_at": read["read_at"], "summary_verdict": summary,
                           "record_summary": {"status": rec["status"], "title": rec["title"],
                                              "description": rec["fields"].get("description")}},
                "verdicts": verdicts, "sources": sources, "policy_results": rules}
