"""The Brain's DSPy modules (context/brain.py)."""
import dspy

from reqagent.config.loader import load_config
from reqagent.context import brain
from reqagent.context.schemas import Reasoning
from tests.context import fixtures as fx

CONFIG = load_config(fx.__file__.rsplit("/tests/", 1)[0] + "/config")


def test_extract_items_is_chain_of_thought_with_typed_reasoning():
    module, _ = brain.module(CONFIG, "extract_items")
    from reqagent.gateways.evidence_trail import EvidenceFirst

    assert isinstance(module, EvidenceFirst)  # the model is asked for the evidence first, never for "reasoning"
    assert list(module.predict.signature.output_fields) == ["evidence_trail", "part_results", "items"]
    sig = module.signature  # what it returns: the trail as `reasoning`, typed
    assert sig.output_fields["reasoning"].annotation is Reasoning
    assert list(sig.output_fields) == ["reasoning", "part_results", "items"]  # the same fields, in the same order
    assert "reasoning" not in brain.ExtractItems.output_fields  # added by the module, not by hand


def test_latest_template_version_by_number_not_by_text():
    old = CONFIG.templates["extract_items@1.0.0"]
    templates = {"extract_items@1.9.0": old | {"instructions": "nine"}, "extract_items@1.10.0": old | {"instructions": "ten"}}
    module, template_id = brain.module(CONFIG.model_copy(update={"templates": templates}), "extract_items")
    assert template_id == "extract_items@1.10.0" and module.predict.signature.instructions == "ten"
