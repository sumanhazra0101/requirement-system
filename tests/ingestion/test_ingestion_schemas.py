"""Ingestion schemas against the spec's 17 worked examples (plan Task 6.0)."""
import copy

import pytest
from pydantic import ValidationError

from reqagent.core import schema_registry as reg

SPEC = "ingestion-layer-spec.md"


def _example(heading_start: str, n: int = 1):
    return copy.deepcopy(next(e.data for e in reg.spec_examples([SPEC]) if e.heading.startswith(heading_start) and e.n == n))


def test_examples_claimed():
    report = reg.check(SPEC)
    assert report.unclaimed == [] and report.invalid == [] and report.skipped == 0, report
    assert report.claimed == 17


def test_locator_variant_matches_part_kind():
    from reqagent.ingestion.schemas import Part

    part = _example("Hop 4")["parts"][0]  # an audio_clip with a time locator
    Part.model_validate(part)
    with pytest.raises(ValidationError, match="locator"):
        Part.model_validate(part | {"locator": {"region": "whole"}})
    text = part | {"kind": "text", "media": None, "speaker": None}
    text["llm_content"] = [{"type": "text", "text": text["llm_content"][0]["text"].replace('kind="audio_clip"', 'kind="text"')}]
    with pytest.raises(ValidationError, match="locator"):
        Part.model_validate(text)  # a text part cannot sit at a time range
    Part.model_validate(text | {"locator": {"channel": "C1", "message_id": "1.2", "thread_id": None, "author": "x",
                                            "sent_at": "2026-10-15T08:00:00Z"}})


def test_llm_content_rendering_fields():
    from reqagent.ingestion.schemas import Part

    part = _example("Hop 5", 2)["parts"][0]  # an image part with its text and image items
    Part.model_validate(part)
    with pytest.raises(ValidationError):
        Part.model_validate(part | {"llm_content": part["llm_content"][1:]})  # no text item
    with pytest.raises(ValidationError):
        Part.model_validate(part | {"llm_content": [part["llm_content"][0]] * 2})  # two text items
    with pytest.raises(ValidationError):
        Part.model_validate(part | {"llm_content": [part["llm_content"][0], {"type": "image", "ref": "x"}]})  # no mime
    wrong_id = {"type": "text", "text": part["llm_content"][0]["text"].replace(part["part_id"], "part_other")}
    with pytest.raises(ValidationError, match="part tag"):
        Part.model_validate(part | {"llm_content": [wrong_id]})


def test_manifest_status_and_event_status_differ_only_for_accepted():
    from reqagent.ingestion.schemas import event_status

    assert event_status("accepted") == "complete" and event_status("partial") == "partial"
    with pytest.raises(ValueError):
        event_status("rejected")  # a fully rejected package sends no event (D9)
