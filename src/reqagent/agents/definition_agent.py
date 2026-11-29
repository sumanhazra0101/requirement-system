"""DefinitionAgent: an agent made only from configuration (plan Task A.4). Its definition's reply_map fills the result
document; a quoted value is a literal (status: "'answered'"). Without a status, it is not_found when every search
returned nothing, and answered otherwise. Evidence parts without a mapped verdict get does_not_address."""
from reqagent.agents.base import TOOL_CALLS, Agent, ReplyInputs
from reqagent.agents.schemas import AgentDefinition


class DefinitionAgent(Agent):
    def __init__(self, services, *, definition: AgentDefinition, **kw):
        super().__init__(services, definition=definition, **kw)

    def definition(self) -> AgentDefinition:
        return self.spec

    def build_reply(self, r: ReplyInputs) -> dict:
        reply = r.mapped()
        searches = [r.output(s.step_id) for s in r.definition.plan if s.call in TOOL_CALLS and r.ran(s.step_id)]
        found = any((o.get("search_record") or {}).get("results", 1) for o in searches if isinstance(o.get("search_record"), dict))
        reply.setdefault("status", "answered" if found or not searches else "not_found")
        if "verdicts" not in reply and r.evidence_ids():
            reply["verdicts"] = [{"part_id": p, "verdict": "does_not_address", "reason": "Not judged by this agent.",
                                  "source_ids": []} for p in r.evidence_ids()]
        return reply
