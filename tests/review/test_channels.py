"""Channels and the inbox (plan Task 11.3; architecture-overview.md §4.2 step 8, §4.10 step 7b, §4.11 rules; B6, GAP-009)."""
import json

import pytest

from reqagent.review.schemas import ChannelMessage
from tests.conformance import contract
from tests.publishing import docs
from tests.review.conftest import review_request
from tests.review.test_service import FEEDBACK, REVIEW

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §4.2 step 8; B6")]
CASE = docs.CASE


def _outbox(channels):
    return sorted(channels.outbox.iterdir()) if channels.outbox.exists() else []


def test_review_request_reaches_inbox_and_outbox(service, channels):
    service.post_review(review_request())
    [item] = channels.inbox(["u-rev-1", "role:requirement_owner"])
    assert (item.kind, item.case_id, item.ref_id, item.recipient) == ("review_request", CASE, REVIEW, "role:requirement_owner")
    assert item.links == [f"/reviews/{REVIEW}", f"docrepo://{CASE}/brd/v1", f"docrepo://{CASE}/erd/v1"]
    eml, slack = _outbox(channels)
    assert eml.suffix == ".eml" and "To: role:requirement_owner" in eml.read_text() and f"/reviews/{REVIEW}" in eml.read_text()
    msg = ChannelMessage.model_validate_json(slack.read_text())
    assert (msg.channel, msg.to, msg.links) == ("slack", "#proj-genai-dlp", item.links)
    service.post_review(review_request())  # posted again (a retry): nobody is told twice
    assert len(channels.inbox(["role:requirement_owner"])) == 1 and len(_outbox(channels)) == 2


def test_channel_message_has_no_content(service, channels):
    """Links only, never document text or the reviewer's comments (B6)."""
    service.post_review(review_request())
    service.decide(REVIEW, "u-rev-1", "rejected", FEEDBACK, confirm_plan=True, channel="inbox")
    service.post_plan(contract.sample_commands(CASE)[("review_channel", "post_plan")])
    brd = docs.document("brd")
    texts = [r["statement"] for r in brd["requirements"]] + [f["comment"] for f in FEEDBACK] + [brd["title"]]
    sent = [p.read_text() for p in _outbox(channels)] + [i.model_dump_json() for i in channels.inbox(["role:requirement_owner"])]
    kinds = [json.loads(p.read_text())["kind"] for p in _outbox(channels) if p.suffix == ".json"]
    assert kinds == ["review_request", "review_closed", "revision_plan"]
    for text in texts:
        assert not any(text in s for s in sent), text


def test_hold_notifies_class_owner_role(channels):
    hold = contract.sample_commands(CASE)[("guardrail_owner", "post")]
    assert channels.post(hold) is None
    [item] = channels.inbox([f"role:{hold.owner_role}"])
    assert (item.kind, item.ref_id, item.links) == ("hold", hold.hold_id, [f"/holds/{hold.hold_id}"])
    assert channels.inbox(["role:requirement_owner"]) == []
