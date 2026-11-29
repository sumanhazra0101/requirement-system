"""Rationale and value checks (consolidation-layer-spec.md K3; architecture-overview.md §3.1; plan Task 10.3, D3)."""
import pytest

from reqagent.consolidation import rationale_checks as rc
from reqagent.consolidation import schemas as s
from reqagent.consolidation.intake import Sources
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K3")


def _sources() -> tuple[s.Intake, Sources]:
    intake = s.Intake.model_validate(fx.spec("K1 Intake#2"))
    docs = {d["task_id"]: d for d in fx.result_docs().values()}
    return intake, Sources(parts={p.part_id: p for p in fx.parts()}, docs=docs)


def _drafted() -> dict[str, s.DraftOutput]:
    return {t: s.DraftOutput.model_validate(fx.draft_answer(t)) for t in ("T4", "T7", "T9")}


def _run(drafts, redraft=None, intake=None, src=None):
    i, sr = _sources()
    calls = []

    def again(topic_id, errors):
        calls.append((topic_id, errors))
        return redraft(topic_id, errors) if redraft else drafts[topic_id]

    out = rc.check_round(drafts, intake or i, src or sr, policies=fx.POLICIES, redraft=again)
    return out, calls


def _edit(drafts, req_id, fn):
    for t, out in drafts.items():
        reqs = [s.Requirement.model_validate(fn(r.model_dump(by_alias=True))) if r.req_id == req_id else r for r in out.requirements]
        drafts[t] = out.model_copy(update={"requirements": reqs})
    return drafts


def test_round_1_passes_as_in_the_spec():
    out, calls = _run(_drafted())
    assert fx.drop_none(out.result.model_dump(mode="json")) == fx.drop_none(fx.spec("K3 Rationale and value checks#1"))
    assert calls == [] and [r.req_id for r in out.requirements] == ["FR-02", "FR-04", "FR-07", "FR-09"]


def test_fabricated_quote_removed():
    def fake(r):
        r["rationale"][1]["source"]["quote"] = "Blocking is mandatory for every channel."
        return r
    drafts = _edit(_drafted(), "FR-02", fake)
    out, calls = _run(drafts)  # the rebuild returns the same fabricated quote
    fr02 = next(r for r in out.requirements if r.req_id == "FR-02")
    assert [x.n for x in fr02.rationale] == [1, 3, 4] and fr02.rationale[-1].from_ == [1, 3]
    assert out.result.dropped_steps == [s.DroppedStep(req_id="FR-02", n=2, check="sources_verbatim")]
    assert out.result.unverified[0].req_id == "FR-02" and "sources_verbatim" in out.result.unverified[0].reasons[0]


def test_rebuild_once_then_unverified():
    bad = _edit(_drafted(), "FR-09", lambda r: r | {"statement": r["statement"] + " Owned by DLP-999."})
    out, calls = _run(bad)
    assert len(calls) == 1 and calls[0][0] == "T7" and any("statement_values_in_steps" in e for e in calls[0][1])
    assert out.result.rebuilt == ["FR-09"] and [u.req_id for u in out.result.unverified] == ["FR-09"]
    good = _drafted()
    out, calls = _run(_edit(_drafted(), "FR-09", lambda r: r | {"statement": r["statement"] + " Owned by DLP-999."}),
                      redraft=lambda t, e: good[t])
    assert len(calls) == 1 and out.result.rebuilt == ["FR-09"] and out.result.unverified == []
    assert next(c for c in out.result.checked if c.req_id == "FR-09").passed


def test_value_not_in_source_fails():
    out, _ = _run(_edit(_drafted(), "FR-02", lambda r: r | {"fields": r["fields"] | {"tracked_in": "DLP-999"}}))
    assert next(c for c in out.result.checked if c.req_id == "FR-02").failed == ["statement_values_in_steps"]


def test_inference_brings_no_new_facts_and_cites_earlier_steps():
    def new_fact(r):
        r["rationale"][3]["text"] += " DLP-777 covers the rest."
        return r
    out, _ = _run(_edit(_drafted(), "FR-04", new_fact))
    assert ("FR-04", 4, "no_new_facts_in_inference") in {(d.req_id, d.n, d.check) for d in out.result.dropped_steps}

    def later(r):
        r["rationale"][3]["from"] = [1, 5]
        return r
    out, _ = _run(_edit(_drafted(), "FR-04", later))
    assert "inference_cites_earlier_steps" in next(c for c in out.result.checked if c.req_id == "FR-04").failed


def test_rests_on_evidence_or_decision():
    def findings_only(r):
        r["rationale"] = [x for x in r["rationale"] if x["type"] == "finding"]
        return r
    out, _ = _run(_edit(_drafted(), "FR-09", findings_only))
    fr09 = next(c for c in out.result.checked if c.req_id == "FR-09")
    assert "rests_on_evidence_or_decision" in fr09.failed


def test_criticality_only_when_a_quote_states_it():
    out, _ = _run(_edit(_drafted(), "FR-09", lambda r: r | {"criticality": "high"}))
    assert "no_made_up_values" in next(c for c in out.result.checked if c.req_id == "FR-09").failed
    assert next(r for r in out.requirements if r.req_id == "FR-09").criticality is None  # a value nobody stated stays empty


def test_failed_task_marks_unverified():
    intake, src = _sources()
    intake = intake.model_copy(update={"results": intake.results | {"task-RC-2026-0142-live-0002": s.ResultSummary(status="failed")}})
    src.failed = {"task-RC-2026-0142-live-0002": "tool_error"}
    del src.docs["task-RC-2026-0142-live-0002"]  # a failed task has no result document
    out, calls = _run(_drafted(), intake=intake, src=src)
    assert calls == []  # a mark, not a rebuild
    assert out.result.unverified == [s.Unverified(req_id="FR-09", reasons=["task-RC-2026-0142-live-0002 failed: tool_error"])]
