"""Orchestrator schemas, from architecture-overview.md (plan Task O.0)."""
import pytest
import yaml
from pydantic import ValidationError

from reqagent.core import messages as m
from reqagent.core import schema_registry as reg

FLOW_MESSAGES = {  # every message in the master flow table and sequence diagram -> its model
    "package.ingested": m.PackageIngested, "context.run": m.ContextRun, "context.completed": m.ContextCompleted,
    "agent.run": m.AgentRun, "agent.completed": m.AgentCompleted, "consolidation.run": m.ConsolidationRun,
    "consolidation.held": m.ConsolidationHeld, "guardrail.review.request": m.GuardrailReviewRequest,
    "guardrail.review.decided": m.GuardrailReviewDecided, "consolidation.resume": m.ConsolidationResume,
    "consolidation.completed": m.ConsolidationCompleted, "publish.request": m.PublishRequest,
    "publish.completed": m.PublishCompleted, "review.request": m.ReviewRequest, "review.decided": m.ReviewDecided,
    "revision.plan": m.RevisionPlan, "context.revise": m.ContextRevise, "context.update": m.ContextUpdate,
    "context.updated": m.ContextUpdated, "consolidation.finalize": m.ConsolidationFinalize,
    "archive.write": m.ArchiveWrite, "archive.written": m.ArchiveWritten,
}


def test_every_flow_message_has_a_model():
    assert m.MESSAGE_MODELS == FLOW_MESSAGES | {
        "context.failed": m.ContextFailed, "consolidation.failed": m.ConsolidationFailed,
        "publish.failed": m.PublishFailed, "package.rejected": m.PackageRejected}


def test_examples_claimed_master():
    r = reg.check("architecture-overview.md")
    assert r.unclaimed == [] and r.invalid == [] and r.claimed + r.skipped == 25, r


def test_review_request_has_no_content_fields():
    for name in m.ReviewRequest.model_fields:
        assert name not in ("statement", "text", "comment", "quote", "requirements")


def test_closed_requires_reason():
    base = dict(event="review.decided", run_id="run-RC-2026-0142-02", case_id="RC-2026-0142", review_id="rev-RC-2026-0142-r2",
                round=2, decided_by="u-1", role="requirement_owner", channel="inbox", decided_at="2026-10-18T10:00:00Z")
    with pytest.raises(ValidationError):
        m.ReviewDecided(**base, decision="closed")
    m.ReviewDecided(**base, decision="closed", close_reason="Customer paused the project.")
    with pytest.raises(ValidationError):
        m.ReviewDecided(**base, decision="rejected", feedback=[])  # rejected needs at least one feedback point


def test_feedback_types_enum_matches_config():
    from pathlib import Path

    cfg = yaml.safe_load((Path(__file__).resolve().parents[2] / "config/feedback_types.yaml").read_text())
    assert set(m.FeedbackItem.model_fields["type"].annotation.__members__) == set(cfg)


def test_every_command_carries_attempt():
    for name, model in m.MESSAGE_MODELS.items():
        if "command" in model.model_fields:
            assert "attempt" in model.model_fields, name


def test_check_catches_a_broken_example():
    ex = next(e for e in reg.spec_examples(["architecture-overview.md"]) if isinstance(e.data, dict) and e.data.get("command") == "agent.run")
    broken = {k: v for k, v in ex.data.items() if k != "limits"} | {"surprise": 1}
    with pytest.raises(ValueError, match="limits"):
        reg._validate("reqagent.orch.agent_run/1.0", broken)
