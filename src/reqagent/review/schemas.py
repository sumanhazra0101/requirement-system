"""Review and channel schemas (plan Task 11.0; architecture-overview.md §4.2 steps 8-9; B6, GAP-005).

A revision plan preview is `RevisionPlan` and a hold decision is `GuardrailReviewDecided`, both in
reqagent.core.messages; they are not defined again here."""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import StringConstraints

from reqagent.core.envelope import Strict
from reqagent.core.messages import ReviewDecided, ReviewRequest
from reqagent.core.schema_registry import spec_schema

# A link is a path in the UI or a repository URL, never text (B6: channels never carry the documents).
Link = Annotated[str, StringConstraints(pattern=r"^(/|docrepo://)\S+$")]
Kind = Literal["review_request", "review_closed", "revision_plan", "hold", "approved"]


def review_key(case_id: str, ref_id: str) -> str:
    """The review record in the case store, as the master names it (§4.2 step 9 feedback_key)."""
    return f"case/{case_id}/reviews/{ref_id}.json"


@spec_schema("reqagent.review.channel_message/1.0", "architecture-overview.md §4.2 step 8, §4.11 rules (links only, B6)")
class ChannelMessage(Strict):
    channel: str  # inbox | email | slack
    to: str  # a person ID, role:<role>, or a channel name
    kind: Kind
    case_id: str
    ref_id: str  # review_id, revision_id or hold_id
    links: list[Link]
    sent_at: datetime


@spec_schema("reqagent.review.inbox_item/1.0", "plan Task 11.3 (the inbox channel); GAP-009")
class InboxItem(Strict):
    item_id: int
    recipient: str
    kind: Kind
    case_id: str
    ref_id: str
    links: list[Link]
    sent_at: datetime


@spec_schema("reqagent.review.session/1.0", "plan GAP-005 (review surface); architecture-overview.md §4.2 steps 8-9")
class ReviewSession(Strict):
    """What the review screen shows: the request (IDs and keys), its state, and the decision once made."""
    review_id: str
    state: Literal["open", "decided", "superseded"]
    request: ReviewRequest
    decision: ReviewDecided | None
