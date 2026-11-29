"""Helpers for running an agent in a test: an agent.run with a real grant, and the spans it emitted."""
from datetime import timedelta

from reqagent.agents.schemas import AgentRunIn
from reqagent.core import messages as m
from tests.capabilities.fakes import CASE


def limits_of(d) -> m.Limits:
    def n(x, default=5):
        return x if isinstance(x, int) else default

    return m.Limits(llm_calls=n(d.limits.llm_calls), loops=d.limits.loops,
                    tool_calls={t: n(v) for t, v in d.limits.tool_calls.items()})


def agent_run(runner, task: dict, *, attempt=1, minutes=5, limits=None, grant_id=None, **changes) -> AgentRunIn:
    d, s = runner.spec, runner.services
    deadline = s.clock() + timedelta(minutes=minutes)
    if grant_id is None:
        grant_id = s.permissions.identity.issue(d.agent_id, CASE, task["task_id"], roles=d.roles, definition_version=d.version,
                                                expires_at=deadline, live_systems=d.live_systems).grant_id
    body = dict(command="agent.run", run_id="run-RC-2026-0142-01", case_id=CASE, task_id=task["task_id"], agent=d.agent_id,
                attempt=attempt, deadline=deadline, limits=limits or limits_of(d), access_grant=grant_id, agent_task=task)
    return AgentRunIn.model_validate(body | changes)


def shell_spans(exporter, agent_id: str) -> list[str]:
    """The agent's shell and step spans, in the order they started."""
    prefix = f"agent.{agent_id}."
    return [s.name[len(prefix):] for s in sorted(exporter.get_finished_spans(), key=lambda s: s.start_time)
            if s.name.startswith(prefix)]
