"""Policy Agent (multi-agent-layer-spec.md §7; plan Task 9.6), run by the consolidation layer's policy check (K6).

Public interface for the consolidation layer: `check_policies(agent, policy_input, deadline=..., round_=...)` returns the
agent.completed and the §7 S6 output, `PolicyResults`. Its input is the §7 input (`PolicyAgentInput`), not an agent.run:
this module wraps it in one for the shell, with a grant scoped to the case and round (D19). Text policies are judged
here and nowhere else (D23); rule-type policies by code in S3. Marks are flags, never blocks. Past the deadline, the
requirements not yet judged get policy_unchecked (D32); the attempts and the deadline are the caller's (D18, GAP-023)."""
import json
from datetime import datetime, timedelta

from reqagent.agents.base import Agent, ReplyInputs
from reqagent.agents.definitions import load_definition
from reqagent.agents.schemas import AgentRunIn, FailedCheck, PolicyAgentInput, PolicyResults
from reqagent.core import ids
from reqagent.core import messages as m

GRACE = timedelta(minutes=1)  # the grant outlives the deadline a little, so the marks can still be written


class PolicyAgent(Agent):
    def definition(self):
        return load_definition("policy")

    def build_reply(self, r: ReplyInputs) -> dict:
        inp = r.wc.inputs
        judged = [{k: x[k] for k in ("req_id", "policy_id", "version", "result", "checked_by", "requirement_quote",
                                     "policy_quote", "reason")} for x in (r.output("S4") or {}).get("results", [])]
        code = [{"req_id": x["about"], "policy_id": x["policy_id"], "version": x["version"], "result": x["result"],
                 "checked_by": "code", "reason": x["reason"]} for x in (r.output("S3") or {}).get("results", [])]
        versions = {p["policy_id"]: p["version"] for p in (r.output("S1") or {}).get("policies", [])}
        na = [{"req_id": x["req_id"], "policy_id": x["policy_id"], "version": versions.get(x["policy_id"], ""),
               "result": "not_applicable", "checked_by": "code", "reason": x["reason"]}
              for x in (r.output("S2") or {}).get("not_applicable", [])]
        return {"case_id": inp["case_id"], "round": inp["round"], "draft_key": inp["draft_key"], "results": judged + code + na,
                "policy_flags": (r.output("S6") or {}).get("policy_flags", [])}

    def extra_checks(self, draft, r: ReplyInputs):
        checked = r.output("S5")
        if checked and not checked["passed"]:
            return [FailedCheck(check="quotes_verbatim", detail=f"quotes not in the requirement or policy: {checked['failed']}")]
        missing = [x["req_id"] for x in draft["results"] if x["result"] == "does_not_match_policy" and not x.get("reason")]
        return [FailedCheck(check="reason_present", detail=f"no reason for {missing}")] if missing else []


def policy_run(inp: PolicyAgentInput, *, grant_id: str, deadline: datetime, run_id: str | None = None, attempt: int = 1,
               definition=None) -> AgentRunIn:
    """The §7 input as the shell's agent.run: task policy-<case>-r<round> (D19), limits from the input's size (§7).
    ponytail: an A7 reply-check repair re-runs every requirement's judge and may still hit limit_reached; count it too
    if that shows up."""
    d = definition or load_definition("policy")
    task_id = ids.policy_task_id(inp.case_id, inp.round)
    texts = len(inp.requirements)
    task = m.AgentTask(task_id=task_id, dispatch_id=f"policy-{inp.case_id}-r{inp.round}", topic_id="policy", depends_on=[],
                       need="policy_check_of_draft", agent=d.agent_id, inputs=inp.model_dump(mode="json"), evidence=[],
                       policies=[], tools=list(d.tools), budget={}, reply_schema=d.reply_schema)
    return AgentRunIn(command="agent.run", run_id=run_id or f"policy-{inp.case_id}-r{inp.round}", case_id=inp.case_id,
                      task_id=task_id, agent=d.agent_id, attempt=attempt, deadline=deadline, access_grant=grant_id,
                      # one call per requirement (§7), and room for M5's one repair of each (7.12)
                      limits=m.Limits(llm_calls=2 * max(1, texts), loops=d.limits.loops,
                                      tool_calls={"policy_registry.read": max(1, len(inp.policy_index))}),
                      agent_task=task)


def check_policies(agent: PolicyAgent, inp: PolicyAgentInput, *, deadline: datetime, attempt: int = 1,
                   requested_by: str = "consolidation") -> tuple[m.AgentCompleted, PolicyResults | None]:
    """Run the Policy Agent on a draft. Returns agent.completed and, unless it failed, the §7 S6 output."""
    d, s = agent.spec, agent.services
    grant = s.permissions.identity.issue(d.agent_id, inp.case_id, ids.policy_task_id(inp.case_id, inp.round), roles=d.roles,
                                         definition_version=d.version, expires_at=deadline + GRACE, requested_by=requested_by)
    reply = agent.run(policy_run(inp, grant_id=grant.grant_id, deadline=deadline, attempt=attempt, definition=d))
    if reply.result_key is None:
        return reply, None
    return reply, PolicyResults.model_validate(json.loads(s.objects.get(reply.result_key)))
