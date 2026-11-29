"""K6 Policy check: the Policy Agent stage (consolidation-layer-spec.md K6; multi-agent-layer-spec.md §7).

The layer starts the Policy Agent on the K2-K5 draft (D27: `draft_key` is case/<id>/work/draft_requirements_r<n>.json),
holds its deadline (D18: limits.task.deadline_minutes.policy) and its attempts (GAP-023: limits.task.attempts), and adds
its usage to the layer's. Field names follow D29: statement -> text, product_area from the case, evidence_part_ids from
the rationale's evidence steps. A mismatch is a mark, never a stop. If the agent fails every attempt, or the deadline is
reached, every requirement it didn't check is marked policy_unchecked (D32) and the round goes on.

`check_policies(request, *, deadline, attempt)` is the agent's entry point (reqagent.agents.policy.check_policies, bound
to an agent by the layer): it returns PolicyResults, or None when the agent replied without a result."""
from datetime import datetime, timedelta

from reqagent.agents.schemas import PolicyAgentInput, PolicyRequirement
from reqagent.consolidation import schemas as s
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import MarkClass


def request(reqs: list[s.Requirement], intake: s.Intake) -> PolicyAgentInput:
    return PolicyAgentInput(
        case_id=intake.case_id, round=intake.round, draft_key=ids.draft_requirements_key(intake.case_id, intake.round),
        policy_index=intake.policy_index,
        requirements=[PolicyRequirement(req_id=r.req_id, text=r.statement, product_area=intake.case_facts.product_area,
                                        fields=r.fields, evidence_part_ids=[x.source.part_id for x in r.rationale if x.type == "evidence"])
                      for r in reqs])


def check(reqs: list[s.Requirement], intake: s.Intake, *, check_policies, config, clock) -> tuple[s.PolicyCheckOutput, dict]:
    """Returns the policy results and marks, and the Policy Agent's usage."""
    inp = request(reqs, intake)
    deadline: datetime = clock() + timedelta(minutes=config.limits.task.deadline_minutes["policy"])
    result, missed = None, False
    for attempt in range(1, config.limits.task.attempts + 1):
        try:
            result = check_policies(inp, deadline=deadline, attempt=attempt)
        except Exception:  # noqa: BLE001 - a failed Policy Agent never stops the round (§10)
            result = None
        if result is not None:
            break
        if clock() >= deadline:
            missed = True
            break
    usage = {"llm_calls": result.usage.llm_calls, "tool_calls": dict(result.usage.tool_calls)} if result else {"llm_calls": 0}
    if missed:
        usage["deadline_missed"] = True
    if result is None:
        flags = [m.PolicyFlag(req_id=r.req_id, policy_id=p.policy_id, mark=MarkClass.policy_unchecked,
                              reason="The Policy Agent did not check this requirement.") for r in reqs for p in intake.policy_index]
        return s.PolicyCheckOutput(results=[], policy_flags=flags), usage
    return s.PolicyCheckOutput(results=result.results, policy_flags=result.policy_flags), usage
