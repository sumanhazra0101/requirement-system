"""Scripted reviewer (plan Task 11.4): replays dataset/reviews/<case>/round-n.json through the review service.
Until the dataset lands, the files here follow the same shape (architecture-overview.md §4.2 step 9)."""
import json
from pathlib import Path

import pytest

from reqagent.review.scripted import ScriptedReviewer
from tests.publishing import docs
from tests.review.conftest import PEOPLE, review_request

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §4.2 step 9")]
REVIEWS = Path(__file__).parent / "reviews" / docs.CASE


def test_rounds_applied_in_order(service, decided):
    scripted = ScriptedReviewer(REVIEWS, service)
    for n in (1, 2):
        service.post_review(review_request(n, run_id=f"run-{docs.CASE}-0{n}"))
        scripted.answer(f"rev-{docs.CASE}-r{n}")
    assert [(d.round, d.decision) for d in decided] == [(1, "rejected"), (2, "approved")]
    assert [f.feedback_id for f in decided[0].feedback] == ["fb-r1-01", "fb-r1-02", "fb-r1-03"]
    assert decided[0].channel == "slack" and decided[0].decided_by == "u-rev-1"


def test_one_file_replays_that_round(service, decided):
    service.post_review(review_request())
    ScriptedReviewer(REVIEWS / "approve-round-1.json", service).answer(f"rev-{docs.CASE}-r1")
    assert [(d.round, d.decision) for d in decided] == [(1, "approved")]


def test_scripted_user_has_reviewer_role(service, tmp_path):
    for path in REVIEWS.glob("*.json"):
        user = json.loads(path.read_text())["decided_by"]
        assert "requirement_owner" in PEOPLE[user].roles, path.name
    (tmp_path / "round-1.json").write_text(json.dumps(json.loads((REVIEWS / "approve-round-1.json").read_text()) | {"decided_by": "u-sub-1"}))
    service.post_review(review_request())
    with pytest.raises(PermissionError):
        ScriptedReviewer(tmp_path, service).answer(f"rev-{docs.CASE}-r1")


DATASET = Path(__file__).parents[2] / "dataset" / "reviews" / docs.CASE


def _live_pack(objects, round_=1):
    """A review pack numbered as a live run numbers it: the spec's FR-09 (DLP-517) is FR-13 here, and FR-09 is the
    "logging is fine" requirement; the contractors question is T15-n1, and a requirement also mentions contractors."""
    from reqagent.core import ids

    def req(req_id, statement):
        return {"req_id": req_id, "statement": statement, "rationale_ref": req_id, "marks": []}

    def step(n, quote, type_="evidence"):
        return {"n": n, "type": type_, "text": "The case says this.", "source": {"quote": quote, "part_id": f"part_00000000_e1_{n:04d}"}}

    pack = {"case_id": docs.CASE, "round": round_, "requirements": [
        req("FR-01", "About 5,200 developers, and more than 3,000 of them are in Pune."),
        req("FR-09", "As we agreed last quarter, logging is fine for internal tools."),
        req("FR-13", "Block uploads of source code to GenAI tools (tracked in DLP-482)."),
        req("FR-15", "Contractors on vendor laptops are in scope.")],
        "rationales": {"FR-01": [step(1, "Some warn contractors and block employees, some the other way round.")],
                       "FR-09": [step(1, "As we agreed last quarter, logging is fine for internal tools.")],
                       "FR-13": [step(1, "Block uploads of source code to GenAI tools (tracked in DLP-482)."),
                                 step(2, "Northwind: coding-assistant plugin evaluation (DLP-517); configuration workshop."),
                                 step(3, "Block for contractors too. They are covered like employees.", "decision")],
                       "FR-15": "…as in K2…"},
        "open_questions": [{"question_id": "T4-n1", "question": "What happens when a scan is slow, or fails?"},
                           {"question_id": "T15-n1", "question": "# Open questions\nContractors on vendor laptops: block or warn?"}]}
    key = ids.review_pack_key(docs.CASE, round_)
    objects.put(key, json.dumps(pack).encode(), write_once=False)
    return key


def _decide_live(service, objects, folder, round_=1):
    key = _live_pack(objects, round_)
    service.post_review(review_request(round_, run_id=f"run-{docs.CASE}-0{round_}", review_pack_key=key, open_question_ids=["T4-n1", "T15-n1"]))
    return ScriptedReviewer(folder, service).answer(f"rev-{docs.CASE}-r{round_}")


def test_dataset_points_find_their_targets_by_meaning(service, objects):
    """The dataset's reviews name each target by a phrase from the case, so a live run's own numbering doesn't move
    them: the recheck goes to the requirement citing DLP-517, the answer to the contractors question, the edit to the
    "logging is fine for internal tools" requirement, and round 2's point to the DLP-482 requirement."""
    r1 = _decide_live(service, objects, DATASET / "round-1.json")
    assert [(f.type, f.about) for f in r1.feedback] == [("answer", {"question_id": "T15-n1"}), ("edit", {"req_id": "FR-09"}),
                                                        ("recheck", {"req_id": "FR-13"})]
    r2 = _decide_live(service, objects, DATASET / "round-2.json", 2)
    assert [(f.type, f.about) for f in r2.feedback] == [("missing_or_wrong", {"req_id": "FR-13"})]


def test_answer_targets_only_its_question(service, objects, tmp_path):
    """"contractors" is also in FR-01's evidence and FR-15's statement: an answer still goes to the open question only."""
    path = tmp_path / "round-1.json"
    path.write_text(json.dumps(json.loads((DATASET / "round-1.json").read_text()) | {"feedback": [
        {"feedback_id": "fb-r1-01", "type": "answer", "about": {"question_id": "T11-n1", "req_id": "FR-15"}, "about_quote": "contractors",
         "comment": "Block for contractors too."}]}))
    [f] = _decide_live(service, objects, path).feedback
    assert f.about == {"question_id": "T15-n1"}


def test_a_statement_match_wins_over_an_evidence_match(service, objects, tmp_path):
    path = tmp_path / "round-1.json"
    path.write_text(json.dumps(json.loads((DATASET / "round-1.json").read_text()) | {"feedback": [
        {"feedback_id": "fb-r1-01", "type": "remove", "about": {}, "about_quote": "Contractors", "comment": "Out of scope."}]}))
    [f] = _decide_live(service, objects, path).feedback
    assert f.about == {"req_id": "FR-15"}  # FR-01 only quotes it; a past decision step (FR-13) never counts


def test_a_target_this_review_lacks_is_refused_not_guessed(service, objects, tmp_path, decided):
    """No point lands on a requirement by position: an ID this review lacks, or a phrase nothing matches, is refused."""
    for about, quote in (({"req_id": "FR-07"}, None), ({"req_id": "FR-09"}, "Copilot Workspace")):
        path = tmp_path / "round-1.json"
        point = {"feedback_id": "fb-r1-01", "type": "edit", "about": about, "comment": "x"} | ({"about_quote": quote} if quote else {})
        path.write_text(json.dumps(json.loads((DATASET / "round-1.json").read_text()) | {"feedback": [point]}))
        service.post_review(review_request(1, review_pack_key=_live_pack(objects), open_question_ids=["T15-n1"]))
        with pytest.raises(LookupError):
            ScriptedReviewer(path, service).answer(f"rev-{docs.CASE}-r1")
    assert decided == []
