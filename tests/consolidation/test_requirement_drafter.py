"""Requirement drafter (consolidation-layer-spec.md K2, §5.2; plan Task 10.2). The model's answers come from a scripted
gateway holding the spec's own K2 outputs; no test calls a model."""
import pytest

from reqagent.consolidation import requirement_drafter as rd
from reqagent.consolidation import schemas as s
from reqagent.consolidation.intake import Sources
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K2")


def _intake() -> tuple[s.Intake, Sources]:
    intake = s.Intake.model_validate(fx.spec("K1 Intake#2"))
    return intake, Sources(topic_policies={"T4": [fx.sec017()], "T7": [], "T9": []})


def _draft_all(gateway, intake=None, src=None, previous=None):
    intake, src2 = intake or _intake()[0], src or _intake()[1]
    return rd.draft_round(intake, src2, config=fx.config(), gateway=gateway, objects=fx.MemoryObjects(), run_id="run-RC-2026-0142-01",
                          previous_provenance=previous)


def test_input_for_t4_is_the_spec_example():
    intake, src = _intake()
    got = rd.draft_input(intake.topics[0], intake, src, fx.config())
    assert fx.drop_none(got.model_dump(mode="json")) == fx.drop_none(fx.spec("K2 Requirement drafter#1"))


def test_fr04_rationale_matches_spec_example_shape():
    drafted = _draft_all(fx.ScriptedGateway(fx.script()))
    fr04 = next(r for r in drafted.requirements if r.req_id == "FR-04")
    expected = next(r for r in fx.spec("K2 Requirement drafter#2")["requirements"] if r["req_id"] == "FR-04")
    assert [x.model_dump(mode="json", by_alias=True, exclude_none=True) for x in fr04.rationale] == expected["rationale"]
    assert drafted.outputs["T4"].reasoning_ref == "case/RC-2026-0142/consolidation/round-1/reasoning/requirement_drafter-T4.json"


def test_one_call_per_topic():
    """T11 is an open question only: it is not drafted, it goes to the review as an open question."""
    gw = fx.ScriptedGateway(fx.script())
    drafted = _draft_all(gw)
    assert gw.steps() == ["draft_requirements:T4", "draft_requirements:T7", "draft_requirements:T9"]
    assert [r.req_id for r in drafted.requirements] == ["FR-02", "FR-04", "FR-09", "FR-07"] and drafted.not_drafted == []
    assert drafted.calls == 3


def test_every_requirement_has_why():
    """An answer with a requirement that has no rationale fails the schema: one repair carries the errors, and a second
    bad answer leaves the topic not drafted, listed for the review pack."""
    bad = fx.draft_answer("T9")
    bad["requirements"][0]["rationale"] = []
    gw = fx.ScriptedGateway(fx.script() | {"draft_requirements:T9": bad})
    drafted = _draft_all(gw)
    assert gw.steps().count("draft_requirements:T9") == 2 and gw.calls[-1]["inputs"]["draft_input"]["errors"]
    assert "FR-07" not in [r.req_id for r in drafted.requirements] and drafted.not_drafted == ["T9"]


def test_no_estimates():
    bad = fx.draft_answer("T9")
    bad["requirements"][0]["estimate"] = "3 days"
    drafted = _draft_all(fx.ScriptedGateway(fx.script() | {"draft_requirements:T9": [bad, fx.draft_answer("T9")]}))
    fr07 = next(r for r in drafted.requirements if r.req_id == "FR-07")
    assert fr07.estimate is None and drafted.calls == 4


def test_req_ids_stable_round_2():
    """IDs are kept across rounds by the previous provenance index (plan GAP-018): a requirement keeps its ID only in its
    own topic; an ID already used by another topic is replaced by the next free one."""
    previous = fx.spec("K10 Provenance and review pack#1")
    stolen = fx.draft_answer("T9")
    stolen["requirements"][0]["req_id"] = "FR-02"  # FR-02 belongs to T4
    drafted = _draft_all(fx.ScriptedGateway(fx.script() | {"draft_requirements:T9": stolen}), previous=previous)
    assert [r.req_id for r in drafted.requirements] == ["FR-02", "FR-04", "FR-09", "FR-10"]
    drafted = _draft_all(fx.ScriptedGateway(fx.script()), previous=previous)
    assert [r.req_id for r in drafted.requirements] == ["FR-02", "FR-04", "FR-09", "FR-07"]


def test_unavailable_model_fails_the_round():
    gw = fx.ScriptedGateway(fx.script() | {"draft_requirements:T7": ModelCallFailed(ReasonCode.tool_unavailable, "no provider")})
    with pytest.raises(Exception) as e:
        _draft_all(gw)
    assert getattr(e.value, "reason", None) == ReasonCode.tool_unavailable


def test_reasoning_refs_checked():
    """M4: a requirement's reasoning_steps must name thoughts that exist; otherwise the answer is repaired once."""
    bad = fx.draft_answer("T4")
    bad["requirements"][0]["reasoning_steps"] = [99]
    gw = fx.ScriptedGateway(fx.script() | {"draft_requirements:T4": [bad, fx.draft_answer("T4")]})
    _draft_all(gw)
    assert gw.steps().count("draft_requirements:T4") == 2
    assert any("99" in e for e in gw.calls[1]["inputs"]["draft_input"]["errors"])


def test_drafter_and_critic_reason_with_chain_of_thought():
    """Both model steps are dspy.ChainOfThought with the typed `structured` reasoning as the rationale field, so the
    reasoning comes first; the model gateway reads the module's signature, with the same field names as before."""
    import dspy

    from reqagent.capabilities.schemas import Reasoning
    from reqagent.consolidation import brain

    for step, outputs in (("draft_requirements", ["reasoning", "requirements", "context_notes"]),
                          ("critique_requirements", ["reasoning", "findings"])):
        module, _ = brain.module(fx.config(), step)
        from reqagent.gateways.evidence_trail import EvidenceFirst

        assert isinstance(module, EvidenceFirst), step  # asked for `evidence_trail` first, returned as `reasoning`
        assert list(module.predict.signature.output_fields)[0] == "evidence_trail"
        assert list(module.signature.output_fields) == outputs and module.signature.output_fields["reasoning"].annotation is Reasoning
        assert module.signature.instructions == fx.config().templates[_]["instructions"].strip()


def test_chain_of_thought_runs_through_the_model_gateway(tmp_path):
    """The real gateway (with the mock model's raw text) runs the drafter's ChainOfThought: the typed reasoning comes
    back and the code checks pass, as with Predict."""
    from reqagent.core.settings import Settings
    from reqagent.gateways import mock_model
    from reqagent.gateways.model_gateway import ModelGateway

    mock_model._register_steps()
    gw = ModelGateway(fx.config().models, Settings(), recordings=tmp_path, replay=False, make_lm=mock_model.mock_lm)
    drafted = _draft_all(gw)
    assert drafted.not_drafted == [] and drafted.outputs["T4"].reasoning.steps and drafted.requirements


def test_latest_template_by_version_number_not_string_order():
    """1.10.0 is newer than 1.9.0, though it sorts first as a string."""
    from types import SimpleNamespace

    from reqagent.consolidation import brain

    config = SimpleNamespace(templates={f"requirement_draft@{v}": {"step": "draft_requirements", "instructions": v}
                                        for v in ("1.9.0", "1.10.0")})
    module, template_id = brain.module(config, "draft_requirements")
    assert template_id == "requirement_draft@1.10.0" and module.signature.instructions == "1.10.0"


def test_scope_and_context_come_back_as_quoted_notes_not_requirements():
    """A statement about scope, a dependency or background is not something to build: the drafter returns it as a context
    note, copied word for word from one of the topic's items, and the BRD lists it in its own section."""
    note = {"section": "dependency", "part_id": "part_4be1c09d_e1_0048", "quote": "Is that covered under DLP-482?"}
    gw = fx.ScriptedGateway(fx.script() | {"draft_requirements:T4": [fx.draft_answer("T4") | {"context_notes": [note]}]})
    drafted = _draft_all(gw)
    assert [n.model_dump() for n in drafted.outputs["T4"].context_notes] == [note]


def test_a_context_note_not_quoted_from_the_topic_is_repaired():
    bad = fx.draft_answer("T4") | {"context_notes": [{"section": "scope", "part_id": "part_4be1c09d_e1_0042",
                                                       "quote": "The service covers every employee worldwide."}]}
    gw = fx.ScriptedGateway(fx.script() | {"draft_requirements:T4": [bad, fx.draft_answer("T4")]})
    _draft_all(gw)
    assert gw.steps().count("draft_requirements:T4") == 2
    assert any("context note" in e for e in gw.calls[1]["inputs"]["draft_input"]["errors"])
