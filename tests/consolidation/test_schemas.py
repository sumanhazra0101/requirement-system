"""Consolidation schemas against the consolidation spec's worked examples (plan Task 10.0)."""
import copy

import pytest
from pydantic import ValidationError

from reqagent.core import schema_registry as reg

pytestmark = pytest.mark.spec("consolidation-layer-spec.md §3-§6")
SPEC = "consolidation-layer-spec.md"


def _example(ref: str):
    return copy.deepcopy(next(e.data for e in reg.spec_examples([SPEC]) if e.ref == f"{SPEC}#{ref}"))


def test_examples_claimed():
    report = reg.check(SPEC)
    assert report.claimed + report.skipped == 27 and report.unclaimed == [] and report.invalid == [], report


def test_requirement_without_why_invalid():
    from reqagent.consolidation.schemas import DraftOutput

    out = _example("K2 Requirement drafter#2")
    DraftOutput.model_validate(out)
    out["requirements"][0]["rationale"] = []
    with pytest.raises(ValidationError):
        DraftOutput.model_validate(out)


def test_rationale_step_types_enum():
    from reqagent.consolidation.schemas import RationaleStep

    step = {"n": 1, "type": "evidence", "text": "x", "source": {"part_id": "p1", "quote": "q"}}
    RationaleStep.model_validate(step)
    with pytest.raises(ValidationError):
        RationaleStep.model_validate(step | {"type": "guess"})
    with pytest.raises(ValidationError):  # a step other than inference must cite its source
        RationaleStep.model_validate({"n": 1, "type": "finding", "text": "x"})
    with pytest.raises(ValidationError):  # a finding cites a task and its source_id
        RationaleStep.model_validate(step | {"type": "finding"})
    with pytest.raises(ValidationError):  # an inference has no source of its own
        RationaleStep.model_validate(step | {"type": "inference", "from": [1]})


def test_no_estimate_in_a_drafted_requirement():
    from reqagent.consolidation.schemas import DraftOutput

    out = _example("K2 Requirement drafter#2")
    out["requirements"][0]["estimate"] = "3 days"
    with pytest.raises(ValidationError):
        DraftOutput.model_validate(out)
