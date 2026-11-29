"""Publishing and versions (architecture-overview.md §4.11, arrows 15-16, 25-26, 29-30; plan O.7)."""
import pytest

from reqagent.core import messages as m
from reqagent.stores import records as rec
from tests.conformance.fakes import NOW, FakeLayers
from tests.conformance.scenario import load_scenario
from tests.orchestrator.driver import drive, sent

pytestmark = pytest.mark.spec("architecture-overview.md §4.11")
CASE = "RC-2026-0142"


def test_a_failed_draft_publish_still_goes_to_review_with_the_case_store_outputs(pg):
    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.publisher.publish
    layers.publisher.publish = lambda cmd: m.PublishFailed(event="publish.failed", case_id=cmd.case_id, round=cmd.round, mode=cmd.mode,
                                                           reason="tool_unavailable", detail="x", failed_at=NOW) \
        if cmd.mode == "draft" else real(cmd)
    _, layers, _ = drive(pg, "approve_round1", layers)
    [review] = sent(layers, m.ReviewRequest)
    assert review.published == [] and [o.key for o in review.outputs] == [f"case/{CASE}/outputs/brd_v1.json", f"case/{CASE}/outputs/erd_v1.json"]
    assert [f["reason_code"] for f in rec.failures(pg, CASE)] == ["tool_unavailable"] * 3
    assert rec.get_case(pg, CASE)["state"] == "done"


def test_publishing_is_not_a_context_update(pg):
    _, layers, _ = drive(pg, "approve_round1")
    kinds = [type(c).__name__ for c in layers.received]
    draft = next(i for i, c in enumerate(layers.received) if isinstance(c, m.PublishRequest) and c.mode == "draft")
    assert "ContextUpdate" not in kinds[draft:kinds.index("ReviewRequest")]
