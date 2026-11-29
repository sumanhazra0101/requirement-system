"""The Guardrails hold owner (architecture-overview.md §4.10 steps 7b-7c; plan Task 13.7): the request is kept and sent
through the owner's channels, the class owner decides every finding once, and the full decision is kept for the
orchestrator to forward in consolidation.resume."""
import pytest
from pydantic import ValidationError

from reqagent.core import messages as m
from reqagent.ingestion.schemas import Manifest
from reqagent.core.schema_registry import spec_examples
from reqagent.review.holds import HoldClosed, HoldService
from reqagent.review.schemas import review_key
from tests.conformance import contract
from tests.publishing import docs
from tests.review.conftest import PEOPLE

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §4.10")]
CASE = docs.CASE
HOLD = f"hold-{CASE}-r1-01"
FIX = {"finding_id": "gr-r1-01", "decision": "fix", "comment": "Use the person's token, not the address."}


def request(**changes) -> m.GuardrailReviewRequest:
    sample = contract.sample_commands(CASE)[("guardrail_owner", "post")]
    return m.GuardrailReviewRequest.model_validate(sample.model_dump(mode="json") | changes)


@pytest.fixture
def resumed():
    return []


@pytest.fixture
def holds(pg, objects, channels, resumed):
    return HoldService(pg, objects, people=PEOPLE, channels=channels, on_hold_decision=resumed.append)


def test_post_keeps_the_request_and_tells_the_owner_once(holds, channels):
    holds.post(request())
    holds.post(request())  # a retry: nobody is told twice
    [item] = channels.inbox(["role:privacy_owner"])
    assert (item.kind, item.ref_id, item.links) == ("hold", HOLD, [f"/holds/{HOLD}"])
    [r] = holds.requests(HOLD)
    assert (r.owner_role, r.state, r.request.finding_ids, r.decision) == ("privacy_owner", "open", ["gr-r1-01"], None)


def test_owner_decides_and_the_full_decision_is_kept(holds, resumed, objects):
    holds.post(request())
    out = holds.decide_hold(HOLD, "u-priv-1", [FIX])
    assert resumed == [out] and (out.decided_by, out.role, out.case_id) == ("u-priv-1", "privacy_owner", CASE)
    assert holds.decision(CASE, HOLD) == out and out.decisions[0].comment == FIX["comment"]
    assert m.GuardrailReviewDecided.model_validate_json(objects.get(review_key(CASE, f"{HOLD}-privacy_owner"))) == out
    with pytest.raises(HoldClosed):  # each finding is decided once
        holds.decide_hold(HOLD, "u-priv-1", [FIX | {"decision": "allow", "reason": "public"}])


def test_only_the_class_owner_decides(holds, resumed):
    holds.post(request())
    for person in ("u-sec-1", "u-rev-1", "nobody"):
        with pytest.raises(PermissionError):
            holds.decide_hold(HOLD, person, [FIX])
    assert resumed == [] and holds.requests(HOLD)[0].state == "open"


def test_submitter_of_the_case_may_not_decide_its_hold(holds, objects):
    """M8: separation of duties, as for the review."""
    manifest = Manifest.model_validate(next(e.data for e in spec_examples(["ingestion-layer-spec.md"]) if e.heading.startswith("Hop 6")))
    manifest.header.submitted_by = "u-priv-1"
    objects.put(f"s3://reqagent-packages/{CASE}/pkg-2026-10-15-0007/manifest.json", manifest.model_dump_json().encode(), write_once=False)
    holds.post(request())
    with pytest.raises(PermissionError):
        holds.decide_hold(HOLD, "u-priv-1", [FIX])


def test_every_finding_decided_once_with_its_comment_or_reason(holds, resumed):
    holds.post(request(finding_ids=["gr-r1-01", "gr-r1-02"]))
    two = {"finding_id": "gr-r1-02", "decision": "allow", "reason": "A placeholder, not a real key."}
    for bad, error in [([FIX], ValueError), ([FIX, FIX], ValueError), ([FIX, two, two | {"finding_id": "gr-x"}], ValueError),
                       ([FIX | {"comment": None}, two], ValidationError), ([FIX, two | {"reason": ""}], ValidationError)]:
        with pytest.raises(error):
            holds.decide_hold(HOLD, "u-priv-1", bad)
    assert resumed == []
    holds.decide_hold(HOLD, "u-priv-1", [two, FIX])
    assert [d.finding_id for d in holds.decision(CASE, HOLD).decisions] == ["gr-r1-02", "gr-r1-01"]


def test_refused_by_the_orchestrator_the_hold_is_open_again(holds, resumed):
    holds.post(request())
    holds.on_hold_decision = lambda d: (_ for _ in ()).throw(ValueError("refused"))
    with pytest.raises(ValueError):
        holds.decide_hold(HOLD, "u-priv-1", [FIX])
    assert holds.requests(HOLD)[0].state == "open"
    with pytest.raises(LookupError):
        holds.decision(CASE, HOLD)


def test_decision_covers_every_owner_of_the_hold(holds):
    """One hold, two classes with different owners: each owner decides their findings; the record has them all."""
    holds.post(request())
    with pytest.raises(LookupError):
        holds.decision(CASE, HOLD)  # nobody has decided yet
    holds.decide_hold(HOLD, "u-priv-1", [FIX])
    holds.post(request(owner_role="security_owner", channels=[{"type": "inbox", "target": "role:security_owner"}],
                       finding_ids=["gr-r1-02"], classes=["secrets"]))
    with pytest.raises(LookupError):
        holds.decision(CASE, HOLD)  # the security owner has not decided
    holds.decide_hold(HOLD, "u-sec-1", [{"finding_id": "gr-r1-02", "decision": "allow", "reason": "A placeholder."}])
    full = holds.decision(CASE, HOLD)
    assert [(d.finding_id, d.decision) for d in full.decisions] == [("gr-r1-01", "fix"), ("gr-r1-02", "allow")]
    with pytest.raises(LookupError):
        holds.decision("RC-OTHER", HOLD)
