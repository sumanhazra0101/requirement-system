"""Port contract checks. The sample commands are the specs' own worked examples, so a fake or a real layer
is checked against exactly what the specs say it receives. Run on the fakes now (O.2), and on each real layer
when it is stitched in (S1-S6)."""
import copy

from reqagent.core import messages as m
from reqagent.core.schema_registry import spec_examples

ALLOWED_REPLIES = {
    ("context", "run"): (m.ContextCompleted, m.ContextFailed),
    ("context", "revise"): (m.ContextCompleted, m.ContextFailed),
    ("context", "update"): (m.ContextUpdated, m.ContextFailed),
    ("agents", "run"): (m.AgentCompleted,),
    ("consolidation", "run"): (m.ConsolidationCompleted, m.ConsolidationHeld, m.ConsolidationFailed),
    ("consolidation", "resume"): (m.ConsolidationCompleted, m.ConsolidationHeld, m.ConsolidationFailed),
    ("consolidation", "finalize"): (m.ConsolidationCompleted, m.ConsolidationFailed),
    ("publisher", "publish"): (m.PublishCompleted, m.PublishFailed),
    ("review_channel", "post_review"): (type(None),),
    ("review_channel", "post_plan"): (type(None),),
    ("guardrail_owner", "post"): (type(None),),
    ("archive", "write"): (m.ArchiveWritten,),
}


def _example(kind: str, files=("architecture-overview.md", "context-layer-spec.md")) -> dict:
    for e in spec_examples(list(files)):
        if isinstance(e.data, dict) and kind in (e.data.get("command"), e.data.get("schema")):
            return copy.deepcopy(e.data)
    raise LookupError(kind)


def sample_commands(case_id: str) -> dict[tuple[str, str], object]:
    agent_task = next(copy.deepcopy(e.data) for e in spec_examples(["context-layer-spec.md"])
                      if isinstance(e.data, dict) and "reply_schema" in e.data and "need" in e.data)
    agent_run = _example("agent.run") | {"agent_task": agent_task}
    resume = {"command": "consolidation.resume", "case_id": case_id, "round": 1, "hold_id": f"hold-{case_id}-r1-01",
              "decisions": [{"finding_id": "gr-r1-01", "decision": "allow", "reason": "a public company address"}]}
    hold_request = {"command": "guardrail.review.request", "case_id": case_id, "round": 1, "hold_id": f"hold-{case_id}-r1-01",
                    "owner_role": "privacy_owner", "channels": [{"type": "inbox", "target": "role:privacy_owner"}],
                    "finding_ids": ["gr-r1-01"], "classes": ["personal_data"]}
    raw = {
        ("context", "run"): (m.ContextRun, _example("context.run")),
        ("context", "revise"): (m.ContextRevise, _example("context.revise")),
        ("context", "update"): (m.ContextUpdate, _example("context.update")),
        ("agents", "run"): (m.AgentRun, agent_run),
        ("consolidation", "run"): (m.ConsolidationRun, _example("consolidation.run")),
        ("consolidation", "resume"): (m.ConsolidationResume, resume),
        ("consolidation", "finalize"): (m.ConsolidationFinalize, _example("consolidation.finalize")),
        ("publisher", "publish"): (m.PublishRequest, _example("publish.request")),
        ("review_channel", "post_review"): (m.ReviewRequest, _example("review.request")),
        ("review_channel", "post_plan"): (m.RevisionPlan, _example("revision.plan")),
        ("guardrail_owner", "post"): (m.GuardrailReviewRequest, hold_request),
        ("archive", "write"): (m.ArchiveWrite, _example("archive.write")),
    }
    return {k: model.model_validate(data) for k, (model, data) in raw.items()}


def check_all(layers, *, case_id: str, trace_id: str) -> None:
    commands = sample_commands(case_id)
    completed = layers.context.run(commands[("context", "run")])
    for t in getattr(completed, "dispatch", None).tasks if isinstance(completed, m.ContextCompleted) else []:
        body = layers.context.agent_task(case_id, t.task_id)
        assert isinstance(body, m.AgentTask) and body.task_id == t.task_id, "context.agent_task returned another task"
    for (port, method), cmd in commands.items():
        reply = getattr(getattr(layers, port), method)(cmd)
        allowed = ALLOWED_REPLIES[(port, method)]
        assert isinstance(reply, allowed), f"{port}.{method} replied {type(reply).__name__}"
        if reply is not None:
            assert reply.case_id == cmd.case_id, f"{port}.{method} changed the case_id"
            if hasattr(cmd, "run_id") and getattr(reply, "run_id", None) is not None:
                assert reply.run_id == cmd.run_id, f"{port}.{method} changed the run_id"
            if hasattr(cmd, "task_id"):
                assert reply.task_id == cmd.task_id, f"{port}.{method} changed the task_id"
