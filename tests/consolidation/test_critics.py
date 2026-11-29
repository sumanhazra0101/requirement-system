"""Critics (consolidation-layer-spec.md K5; plan Task 10.5)."""
import pytest

from reqagent.consolidation import critics
from reqagent.consolidation import schemas as s
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K5")


def _reqs() -> list[s.Requirement]:
    reqs = [r for t in ("T4", "T7", "T9") for r in s.DraftOutput.model_validate(fx.draft_answer(t)).requirements]
    return sorted(reqs, key=lambda r: int(r.req_id[3:]))


def _intake() -> s.Intake:
    return s.Intake.model_validate(fx.spec("K1 Intake#2"))


def _critique(reqs, gateway=None, **kw):
    return critics.critique(reqs, _intake(), gateway=gateway or fx.ScriptedGateway(fx.script()), config=fx.config(),
                            objects=fx.MemoryObjects(), run_id="run-RC-2026-0142-01", **kw)


def test_round_1_findings_as_in_the_spec():
    report, calls, rules_only = _critique(_reqs())
    assert fx.drop_none(report.model_dump(mode="json")) == fx.drop_none(fx.spec("K5 Critics#1")) | {
        "reasoning_ref": "case/RC-2026-0142/consolidation/round-1/reasoning/critics.json"}
    assert calls == 1 and rules_only == []


def test_fix_pass_as_in_the_spec():
    report, _, _ = _critique(_reqs())
    fixes_asked = []

    def redraft(topic_id, errors):
        fixes_asked.append((topic_id, errors))
        return s.DraftOutput.model_validate(fx.fix_answer(topic_id))

    reqs, fixes, calls = critics.fix_pass(report, _reqs(), redraft=redraft, check=_check)
    assert fixes.model_dump(mode="json", exclude_none=True) == fx.spec("K5 Critics#2")
    assert sorted(t for t, _ in fixes_asked) == ["T7", "T9"] and calls == 2  # once per topic with a fixable finding
    assert next(r for r in reqs if r.req_id == "FR-09").acceptance_criteria == fixes.fixed[0].acceptance_criteria


def _check(requirement):
    from reqagent.consolidation.rationale_checks import fix_failures

    intake, src = fx.round1_sources()
    return fix_failures(requirement, intake, src, policies=fx.POLICIES)


def test_fix_pass_checks_the_new_criteria_against_the_sources():
    """A fix is taken only if the re-drafted requirement passes the rationale checks and its new acceptance criteria state
    nothing (an ID, a number, a named system) that no step has: here "5 seconds" is in no source."""
    report, _, _ = _critique(_reqs())
    made_up = fx.fix_answer("T7")
    made_up["requirements"][0]["acceptance_criteria"] = ["The plugin's transfer is blocked within 5 seconds."]
    reqs, fixes, _ = critics.fix_pass(report, _reqs(), redraft=lambda t, e: s.DraftOutput.model_validate(
        made_up if t == "T7" else fx.fix_answer(t)), check=_check)
    assert fixes.fixed == [] and next(r for r in reqs if r.req_id == "FR-09").acceptance_criteria == []
    assert "cr-r1-02" in fixes.critic_notes and "acceptance_criteria_in_steps" in next(
        n.reason for n in fixes.not_fixed if n.finding_id == "cr-r1-02")


def test_fix_pass_takes_any_fixable_finding():
    """Every fixable finding goes back to the drafter with the findings listed, not only missing acceptance criteria:
    a fixable ambiguity in FR-02's statement is fixed by the re-drafted statement."""
    report, _, _ = _critique(_reqs())
    ambiguous = s.CriticFinding(finding_id="cr-r1-05", check="ambiguity", req_id="FR-02", severity="minor", fixable=True,
                                note="\"GenAI tools\" could mean sanctioned ones too.", reasoning_steps=[1])
    report = report.model_copy(update={"model_findings": [*report.model_findings, ambiguous]})
    clear = fx.draft_answer("T4")
    clear["requirements"][0]["statement"] = "Block uploads of source code to unsanctioned GenAI tools from managed browsers."
    asked = []

    def redraft(topic_id, errors):
        asked.append((topic_id, errors))
        return s.DraftOutput.model_validate(clear if topic_id == "T4" else fx.fix_answer(topic_id))

    reqs, fixes, calls = critics.fix_pass(report, _reqs(), redraft=redraft, check=_check)
    assert any("cr-r1-05" in e and "GenAI tools" in e for t, errs in asked if t == "T4" for e in errs) and calls == 3
    assert next(r for r in reqs if r.req_id == "FR-02").statement == clear["requirements"][0]["statement"]
    assert "cr-r1-05" in [f.finding_id for f in fixes.fixed] and "cr-r1-05" not in fixes.critic_notes


def test_vague_term_flagged():
    reqs = _reqs()
    reqs[0] = reqs[0].model_copy(update={"statement": "Block uploads fast, as needed."})
    found = critics.rule_findings(reqs, _intake(), fx.config())
    vague = [f for f in found if f.check == "vague_terms"]
    assert [(f.req_id, f.fixable) for f in vague] == [("FR-02", False)] and "fast" in vague[0].note and "as needed" in vague[0].note


def test_duplicate_requirements_flagged():
    reqs = _reqs()
    reqs[3] = reqs[3].model_copy(update={"fields": {"tracked_in": "DLP-482", "channel": "browser_upload"}})  # FR-09 as FR-02
    dup = [f for f in critics.rule_findings(reqs, _intake(), fx.config()) if f.check == "duplicate_ids_or_fields"]
    assert [f.req_ids for f in dup] == [["FR-02", "FR-09"]]


def test_every_topic_covered():
    intake = _intake()
    topic = intake.topics[0].model_copy(update={"topic_id": "T12", "task_results": [], "open_question": None})
    intake = intake.model_copy(update={"topics": [*intake.topics, topic]})
    found = [f for f in critics.rule_findings(_reqs(), intake, fx.config()) if f.check == "every_topic_covered"]
    assert len(found) == 1 and "T12" in found[0].note


def test_critic_findings_have_refs():
    """A model finding must name requirements that exist and thoughts that exist; one that doesn't is dropped after the
    one repair, so no finding points at nothing."""
    answer = fx.critic_answer()
    answer["findings"].append({"check": "ambiguity", "req_id": "FR-99", "severity": "minor", "fixable": False, "note": "x",
                               "reasoning_steps": [1]})
    gw = fx.ScriptedGateway({"critique_requirements": answer})
    report, calls, _ = _critique(_reqs(), gateway=gw)
    assert calls == 2 and gw.calls[1]["inputs"]["errors"]
    ids = {r.req_id for r in _reqs()}
    for f in report.model_findings:
        assert ({f.req_id} if f.req_id else set(f.req_ids)) <= ids and f.reasoning_steps
    assert len(report.model_findings) == 2


def test_rules_only_beyond_the_call_limit():
    reqs = _reqs()
    quiet = fx.ScriptedGateway({"critique_requirements": {"reasoning": {"steps": [], "conclusion": "None."}, "findings": []}})
    report, calls, rules_only = _critique(reqs, gateway=quiet, per_call=2)  # one call, for the first 2 requirements
    assert calls == 1 and rules_only == ["FR-07", "FR-09"]


def test_round_2_model_sees_the_whole_set_for_conflicts():
    """§5.4: in round 2 the model's per-requirement checks are for the changed requirements, but the conflict check is on
    the whole set: the model sees every requirement, a conflict between a changed and an unchanged one is kept, and a
    per-requirement finding on an unchanged one is left out."""
    answer = fx.critic_answer()  # FR-07 unconfirmed basis; FR-02 vs FR-07 conflict
    answer["findings"].append({"check": "ambiguity", "req_id": "FR-02", "severity": "minor", "fixable": False, "note": "x",
                               "reasoning_steps": [3]})
    gw = fx.ScriptedGateway({"critique_requirements": answer})
    report, calls, rules_only = _critique(_reqs(), gateway=gw, changed={"FR-07"})
    assert [r["req_id"] for r in gw.calls[0]["inputs"]["requirements"]] == ["FR-02", "FR-04", "FR-07", "FR-09"]
    assert [(f.check, f.req_id or f.req_ids) for f in report.model_findings] == [
        ("unconfirmed_basis", "FR-07"), ("conflicting_requirements", ["FR-02", "FR-07"])]
    assert rules_only == []
