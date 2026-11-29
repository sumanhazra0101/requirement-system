"""Context and memory schemas, checked against the context spec's 34 worked examples (plan Task 7.0)."""
import pytest

from reqagent.context import brain
from reqagent.context import schemas as s
from reqagent.core import schema_registry as reg


@pytest.mark.spec("context-layer-spec.md")
def test_examples_claimed_context_spec():
    report = reg.check("context-layer-spec.md")
    assert report.unclaimed == [] and report.invalid == [], report
    assert report.claimed + report.skipped == 34


def test_window_ranges_expand_to_part_ids():
    w = s.Window(window_id="w11", file="slack.json", part_ids="part_77ad31f0_e1_0051..0053",
                 context_part_ids="part_77ad31f0_e1_0049..0050")
    assert w.part_ids == ["part_77ad31f0_e1_0051", "part_77ad31f0_e1_0052", "part_77ad31f0_e1_0053"]
    assert w.context_part_ids == ["part_77ad31f0_e1_0049", "part_77ad31f0_e1_0050"]


def test_brain_signatures_use_these_models():
    ext, org = brain.ExtractItems, brain.OrganiseTopics
    assert set(ext.input_fields) == {"case_brief", "kinds", "need_catalogue", "window", "errors"}
    assert ext.output_fields["part_results"].annotation == list[s.PartResult]
    assert ext.output_fields["items"].annotation == list[s.PassOneItem]
    assert ext.input_fields["window"].annotation is s.BrainWindow
    assert set(org.input_fields) == {"case_brief", "need_catalogue", "seeded_topics", "items", "errors"}
    assert org.input_fields["items"].annotation == list[s.ItemSummary]
    assert org.output_fields["topics"].annotation == list[s.Topic]
    assert set(org.output_fields) == {"topics", "noise_item_ids"}  # the thoughts are in each topic's reasoning_steps
    assert s.Topic.model_fields["reasoning_steps"].annotation == list[s.Thought]
