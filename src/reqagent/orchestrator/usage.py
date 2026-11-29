"""Usage added up from the event log (architecture-overview.md §4.7: every agent.completed reports usage, and the
orchestrator subtracts it from the case's budget). Taken from the log, not the graph state, so a crash can never
lose any of it. Budgets themselves are enforced in plan task O.12."""
from reqagent.stores import records as rec


def _add(total: dict, llm_calls=0, loops=0, tool_calls=None) -> None:
    total["llm_calls"] += llm_calls or 0
    total["loops"] += loops or 0
    for tool, n in (tool_calls or {}).items():
        total["tool_calls"][tool] = total["tool_calls"].get(tool, 0) + n


def case_usage(pool, case_id: str) -> dict:
    total = {"llm_calls": 0, "loops": 0, "tool_calls": {}}
    for event in rec.events_since(pool, case_id, 0):
        usage = event["envelope"]["body"].get("usage") or {}
        if event["type"] == "agent.completed":
            _add(total, usage.get("llm_calls"), usage.get("loops"), usage.get("tool_calls"))
        elif event["type"] == "consolidation.completed":
            # The top-level llm_calls is already the total; tool calls are reported per part (e.g. the policy agent's).
            nested = {}
            for part in usage.values():
                if isinstance(part, dict):
                    for tool, n in (part.get("tool_calls") or {}).items():
                        nested[tool] = nested.get(tool, 0) + n
            _add(total, usage.get("llm_calls"), usage.get("loops"), usage.get("tool_calls") or nested)
    return total
