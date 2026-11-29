"""Policy check: the Policy Agent stage (consolidation-layer-spec.md K6; plan Task 10.6, D18, D27, D29, D32, GAP-023)."""
from datetime import datetime, timedelta, timezone

import pytest

from reqagent.consolidation import policy_check as pc
from reqagent.consolidation import schemas as s
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K6")
NOW = datetime(2026, 10, 16, 14, 0, tzinfo=timezone.utc)


def _reqs():
    reqs = [r for t in ("T4", "T7", "T9") for r in s.DraftOutput.model_validate(fx.draft_answer(t)).requirements]
    return sorted(reqs, key=lambda r: int(r.req_id[3:]))


def _check(agent, clock=lambda: NOW):
    return pc.check(_reqs(), s.Intake.model_validate(fx.spec("K1 Intake#2")), check_policies=agent, config=fx.config(), clock=clock)


def test_input_follows_d27_and_d29():
    agent = fx.FakePolicyAgent()
    _check(agent)
    request, deadline, attempt = agent.calls[0]
    assert request.draft_key == "case/RC-2026-0142/work/draft_requirements_r1.json" and request.round == 1
    fr04 = next(r for r in request.requirements if r.req_id == "FR-04")
    assert (fr04.text, fr04.product_area, fr04.fields, fr04.evidence_part_ids) == (
        "Block Restricted-class data pasted into unsanctioned GenAI apps.", "GenAI DLP",
        {"enforcement_mode": "block", "channel": "browser"}, ["part_4be1c09d_e1_0042"])
    assert [p.policy_id for p in request.policy_index] == ["POL-SEC-017", "POL-COM-004"]
    assert deadline == NOW + timedelta(minutes=10) and attempt == 1  # the layer holds the deadline (D18)


def test_marks_attached_to_fr07():
    out, usage = _check(fx.FakePolicyAgent())
    expected = fx.spec("K6 Policy Agent#1")
    assert [f.model_dump(mode="json") for f in out.policy_flags] == [
        f | {"mark": "does_not_match_policy"} for f in expected["policy_flags"]]
    got = {r.req_id: r.model_dump(mode="json", exclude_none=True) for r in out.results}
    assert [got[r["req_id"]] for r in expected["results"]] == expected["results"]
    assert usage == {"llm_calls": 2, "tool_calls": {"policy_registry.read": 2}}


def test_retries_by_policy_check():
    agent = fx.FakePolicyAgent(fail_times=2)
    out, _ = _check(agent)
    assert [a for _, _, a in agent.calls] == [1, 2, 3] and out.policy_flags[0].req_id == "FR-07"
    agent = fx.FakePolicyAgent(fail_times=3)
    out, usage = _check(agent)
    assert len(agent.calls) == 3 and {f.mark for f in out.policy_flags} == {"policy_unchecked"}
    assert sorted({f.req_id for f in out.policy_flags}) == ["FR-02", "FR-04", "FR-07", "FR-09"] and out.results == []


def test_deadline_continues_with_policy_unchecked():
    times = iter([NOW, NOW + timedelta(minutes=11)])  # the first attempt ends past the deadline
    agent = fx.FakePolicyAgent(answer=False)
    out, usage = _check(agent, clock=lambda: next(times, NOW + timedelta(minutes=12)))
    assert len(agent.calls) == 1 and usage["deadline_missed"] is True
    assert {f.mark for f in out.policy_flags} == {"policy_unchecked"}
