"""Review service (plan Task 11.2; architecture-overview.md §4.2 steps 8-9, §4.8; B6, M8, M15, GAP-005, GAP-011)."""
import json

import pytest
from pydantic import ValidationError

from reqagent.core import messages as m
from reqagent.core.schema_registry import spec_examples
from reqagent.ingestion.schemas import Manifest
from reqagent.review.schemas import review_key
from reqagent.review.service import ReviewClosed
from tests.publishing import docs
from tests.review.conftest import review_request

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §4.2 steps 8-9, §4.8")]
CASE = docs.CASE
REVIEW = f"rev-{CASE}-r1"
STEP9 = next(e.data for e in spec_examples(["architecture-overview.md"])
             if isinstance(e.data, dict) and e.data.get("event") == "review.decided")
FEEDBACK = [{k: v for k, v in f.items() if k != "feedback_id"} for f in STEP9["feedback"]]


def test_decision_resumes_graph(service, decided, objects):
    """decide() stores the decision with its comments, then hands it on (the composition root resumes the graph)."""
    service.post_review(review_request())
    out = service.decide(REVIEW, "u-rev-1", "rejected", FEEDBACK, confirm_plan=True, channel="slack")
    assert decided == [out] and isinstance(out, m.ReviewDecided)
    want = m.ReviewDecided.model_validate(STEP9)
    assert (out.case_id, out.run_id, out.review_id, out.round, out.decision, out.role, out.channel, out.feedback_key) == \
        (want.case_id, want.run_id, want.review_id, want.round, want.decision, want.role, want.channel, want.feedback_key)
    assert out.feedback == want.feedback  # fb-r1-01.. allocated in order, as in the master's example
    assert service.decision(CASE, REVIEW) == out and service.session(REVIEW).state == "decided"
    assert m.ReviewDecided.model_validate_json(objects.get(review_key(CASE, REVIEW))) == out


def test_closed_needs_a_reason_and_keeps_it(service):
    service.post_review(review_request())
    with pytest.raises(ValidationError):
        service.decide(REVIEW, "u-rev-1", "closed")
    service.decide(REVIEW, "u-rev-1", "closed", close_reason="Customer paused the project.")
    assert service.decision(CASE, REVIEW).close_reason == "Customer paused the project."


def test_submitter_cannot_approve_own_case(service, objects):
    """M8: the submitter of any package of the case may not decide its review, even holding the reviewer role."""
    manifest = Manifest.model_validate(next(e.data for e in spec_examples(["ingestion-layer-spec.md"]) if e.heading.startswith("Hop 6")))
    manifest.header.submitted_by = "u-rev-1"
    objects.put(f"s3://reqagent-packages/{CASE}/pkg-2026-10-15-0007/manifest.json", manifest.model_dump_json().encode(), write_once=False)
    service.post_review(review_request())
    with pytest.raises(PermissionError):
        service.decide(REVIEW, "u-rev-1", "approved")
    with pytest.raises(PermissionError):  # and nobody without the reviewer role
        service.decide(REVIEW, "u-sub-1", "approved")
    assert service.session(REVIEW).state == "open"


def test_invalid_feedback_target_refused(service, decided):
    service.post_review(review_request())
    for bad in ({"type": "edit", "about": {"req_id": "FR-99"}, "comment": "x"},  # no such requirement
                {"type": "answer", "about": {"req_id": "FR-07"}, "comment": "x"},  # an answer is about an open question
                {"type": "answer", "about": {"question_id": "T99-n1"}, "comment": "x"},
                {"type": "accept_flag", "about": {"req_id": "FR-09"}, "comment": "x"},  # FR-09 has no policy flag
                {"type": "praise", "about": {"req_id": "FR-07"}, "comment": "x"}):
        with pytest.raises((ValueError, ValidationError)):
            service.decide(REVIEW, "u-rev-1", "rejected", [bad], confirm_plan=True)
    assert decided == [] and service.session(REVIEW).state == "open"


def test_rejected_needs_the_plan_confirmed(service):
    """M15: the reviewer confirms the revision plan before it runs."""
    service.post_review(review_request())
    with pytest.raises(ValueError, match="plan"):
        service.decide(REVIEW, "u-rev-1", "rejected", FEEDBACK)


def test_second_decision_refused(service, decided):
    """The first decision from any channel counts; the others are refused."""
    service.post_review(review_request())
    service.decide(REVIEW, "u-rev-1", "approved", channel="slack")
    with pytest.raises(ReviewClosed):
        service.decide(REVIEW, "u-rev-1", "closed", close_reason="too late", channel="email")
    assert [d.decision for d in decided] == ["approved"] and service.decision(CASE, REVIEW).decision == "approved"


def test_superseded_review_refuses_decision(service):
    """A newer review request for the case (a package arrived during review) supersedes the open one."""
    service.post_review(review_request())
    service.post_review(review_request(2, run_id=f"run-{CASE}-02"))
    assert service.session(REVIEW).state == "superseded"
    with pytest.raises(ReviewClosed):
        service.decide(REVIEW, "u-rev-1", "approved")


def test_refused_by_the_orchestrator_leaves_the_review_open(pg, objects, channels):
    from tests.review.conftest import PEOPLE
    from reqagent.review.service import ReviewService

    def refuse(_):
        raise PermissionError("not this channel")
    service = ReviewService(pg, objects, people=PEOPLE, channels=channels, on_decision=refuse)
    service.post_review(review_request())
    with pytest.raises(PermissionError):
        service.decide(REVIEW, "u-rev-1", "approved")
    assert service.session(REVIEW).state == "open"


def test_review_pack_read_from_consolidation_output(service):
    service.post_review(review_request())
    pack = service.pack(REVIEW)
    assert [r["req_id"] for r in pack["requirements"]] == ["FR-02", "FR-04", "FR-07", "FR-09"]


def test_plan_preview_shows_what_the_feedback_triggers(pg, objects, channels, decided):
    """M15: before rejecting, the reviewer sees the revision plan the feedback will trigger, built by the orchestrator's
    own rules (§4.8 step 12); a preview decides nothing."""
    from reqagent.core.schema_registry import spec_examples
    from reqagent.review.service import ReviewService
    from tests.conformance.fakes import provenance
    from tests.orchestrator.driver import CONFIG
    from tests.review.conftest import PEOPLE

    T = f"task-{CASE}-"
    tasks = {f"{T}live-0001": "live_system_verifier", f"{T}research-0001": "external_research",
             f"{T}live-0002": "live_system_verifier", f"{T}past-0001": "precedent"}
    asked = []
    service = ReviewService(pg, objects, people=PEOPLE, channels=channels, on_decision=decided.append, config=CONFIG,
                            provenance=lambda case_id, key: asked.append(key) or provenance(case_id, key),
                            case_tasks=lambda case_id: tasks)
    req = review_request()
    reqs = sorted({f["about"]["req_id"] for f in FEEDBACK if "req_id" in f.get("about", {})})
    objects.put(req.review_pack_key, json.dumps({"requirements": [{"req_id": r} for r in reqs]}).encode())  # its own pack
    service.post_review(req)
    plan = service.preview_plan(REVIEW, FEEDBACK)
    spec = m.RevisionPlan.model_validate(next(e.data for e in spec_examples(["architecture-overview.md"])
                                              if isinstance(e.data, dict) and e.data.get("command") == "revision.plan"))
    assert [a.model_dump() for a in plan.actions] == [a.model_dump() for a in spec.actions]
    assert (plan.revision_id, plan.round, plan.from_review_id, plan.brain_started) == (spec.revision_id, 2, REVIEW, False)
    assert asked == [f"case/{CASE}/outputs/provenance_v1.json"]  # the provenance of the version under review
    assert decided == [] and service.session(REVIEW).state == "open"
    with pytest.raises(ValueError):  # the same checks as the decision
        service.preview_plan(REVIEW, [{"type": "edit", "about": {"req_id": "FR-99"}, "comment": "x"}])
    with pytest.raises(ValueError):
        service.preview_plan(REVIEW, [])


def test_plan_preview_needs_its_inputs_wired(service):
    service.post_review(review_request())
    with pytest.raises(NotImplementedError):
        service.preview_plan(REVIEW, FEEDBACK)


def test_an_approval_is_posted_to_slack_and_every_message_is_recorded(service, pg, channels, tmp_path):
    """Once approved, the case's Slack channel gets a link to the approved documents (links only, never their text),
    and every message any channel sends is kept, so the case screen can show what was sent where."""
    import json as _json

    service.post_review(review_request())
    service.decide(REVIEW, "u-rev-1", "approved")
    posts = [_json.loads(p.read_text()) for p in sorted((tmp_path / "outbox").glob("*approved-slack.json"))]
    assert [(p["to"], p["kind"], p["links"]) for p in posts] == [("#proj-genai-dlp", "approved", [f"/cases/{CASE}/documents"])]
    with pg.connection() as conn:
        kinds = {r[0] for r in conn.execute("SELECT kind FROM app.channel_messages WHERE case_id = %s", (CASE,))}
    assert {"review_request", "approved"} <= kinds
