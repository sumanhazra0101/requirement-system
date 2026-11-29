"""Guardrails check and hold (consolidation-layer-spec.md K7, §4 K8; architecture-overview.md §4.10, §5.5; plan Task 10.7).
The resume paths (fix, allow, a finding that comes back) run through the whole layer in test_layer.py."""
import pytest

from reqagent.consolidation import guardrails_check as gc
from reqagent.consolidation import hold
from reqagent.consolidation import schemas as s
from reqagent.guardrails.service import Guardrails
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K7, §4")


def _reqs():
    return [r for t in ("T4", "T7", "T9") for r in s.DraftOutput.model_validate(fx.draft_answer(t)).requirements]


@pytest.fixture(scope="module")
def guardrails():
    return Guardrails(None, config=fx.config())


def _check(reqs, guardrails, **kw):
    texts = gc.texts(reqs, questions=[("T11-n1", "Do we block or only warn for contractors?")])
    return gc.check(texts, check_output=guardrails.check_output, config=fx.config(), round_=1, **kw)


def test_round_1_passes(guardrails):
    got = _check(_reqs(), guardrails)
    expected = fx.spec("K7 Guardrails check#2")
    assert (got.verdict, got.stopping_findings, got.other_findings) == ("pass", [], [])
    assert set(got.escaped_for) == set(expected["escaped_for"])


def test_every_text_field_is_checked():
    texts = gc.texts(_reqs(), questions=[])
    ids = {t.text_id for t, _ in texts}
    assert {"FR-02.statement", "FR-04.statement", "FR-07.statement", "FR-09.statement"} <= ids
    assert {"FR-02.goal", "FR-02.audience", "FR-02.acceptance_criteria.1", "FR-02.rationale.1.text", "FR-02.rationale.1.quote",
            "FR-02.details"} <= ids
    req = gc.request(texts, case_classification="internal")
    assert req.call == "guardrails.check" and req.stopping_classes == ["personal_data", "insider_information", "secrets", "injected_content"]


def test_seeded_personal_data_causes_hold(guardrails):
    reqs = _reqs()
    reqs[3] = reqs[3].model_copy(update={"fields": {"channel": "internal_tools", "owner": "Contact jane.doe@globex.example for access."}})
    got = _check(reqs, guardrails)
    assert got.verdict == "stop"
    [f] = got.stopping_findings
    assert (f.finding_id, f.class_, f.req_id, f.location["field"]) == ("gr-r1-01", "personal_data", "FR-07", "details")
    start, end = map(int, f.location["chars"].split("-"))
    details = next(t.text for t, _ in gc.texts(reqs, questions=[]) if t.text_id == "FR-07.details")
    assert details[start:end] == "jane.doe@globex.example"
    event = hold.held(fx.CASE, 1, 1, got.stopping_findings)
    assert event.model_dump(mode="json", by_alias=True) == {
        "event": "consolidation.held", "case_id": fx.CASE, "round": 1, "hold_id": "hold-RC-2026-0142-r1-01",
        "findings": [{"finding_id": "gr-r1-01", "class": "personal_data", "req_id": "FR-07",
                      "location": {"field": "details", "chars": f.location["chars"]}}]}
    assert "jane.doe" not in event.model_dump_json()  # IDs, classes and locations only, never the matched text


def test_policy_mark_does_not_hold(guardrails):
    """A policy mismatch is a mark (§5.5): FR-07's 'logged, not blocked' is not a Guardrails class."""
    reqs = _reqs()
    assert "logged, not blocked" in reqs[3].statement and _check(reqs, guardrails).verdict == "pass"


def test_insider_information_judged_by_audience(guardrails):
    """Internal-only details stop the customer-facing BRD, but not the engineering-only text of the ERD."""
    reqs = _reqs()
    erd_only = reqs[0].model_copy(update={"acceptance_criteria": ["Rollout is embargoed until the earnings call."]})
    got = _check([erd_only, *reqs[1:]], guardrails)
    assert got.verdict == "pass" and [f.class_ for f in got.other_findings] == ["insider_information"]
    brd = reqs[0].model_copy(update={"goal": "Rollout is embargoed until the earnings call."})
    assert _check([brd, *reqs[1:]], guardrails).verdict == "stop"


def test_allow_covers_that_finding_only(guardrails):
    """§4: an allowed finding is decided once, for that text. A new finding of the same class in another field of the
    same requirement, or the allowed field after its text changed (a later fix), stops again."""
    reqs = _reqs()
    reqs[3] = reqs[3].model_copy(update={"fields": {"channel": "internal_tools", "owner": "jane.doe@globex.example"}})
    first = _check(reqs, guardrails).stopping_findings[0]
    allowed = [gc.allow(first, gc.texts(reqs), reason="a public address")]
    assert _check(reqs, guardrails, allowed=allowed).verdict == "pass"
    other_field = [*reqs[:3], reqs[3].model_copy(update={"goal": "Ask jane.doe@globex.example for the list."})]
    assert [f.location["field"] for f in _check(other_field, guardrails, allowed=allowed).stopping_findings] == ["goal"]
    changed = [*reqs[:3], reqs[3].model_copy(update={"fields": {"channel": "internal_tools", "owner": "john.roe@globex.example"}})]
    assert [f.location["field"] for f in _check(changed, guardrails, allowed=allowed).stopping_findings] == ["details"]


def test_unavailable_guardrails_fails_the_round():
    def down(texts):
        raise ConnectionError("guardrails down")
    with pytest.raises(Exception) as e:
        gc.check(gc.texts(_reqs(), questions=[]), check_output=down, config=fx.config(), round_=1)
    assert getattr(e.value, "reason", None) == "tool_unavailable"


def test_escaping_for_channels():
    text = "<@U123> & <https://evil.example|click>"
    assert gc.escape(text, "slack") == "&lt;@U123&gt; &amp; &lt;https://evil.example|click&gt;"
    assert gc.escape(text, "email") == "&lt;@U123&gt; &amp; &lt;https://evil.example|click&gt;"
