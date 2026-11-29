"""Model steps ask for the evidence behind an answer, never for the model's own reasoning. Claude's safeguards decline a
request with a `reasoning` field or "numbered thoughts" in its output (category reasoning_extraction); the evidence
behind a result is allowed. Inside our code the trail is still called `reasoning`, and its checks are unchanged."""
import re
from pathlib import Path

import dspy
import pytest
import yaml
from dspy.utils import DummyLM

from reqagent.capabilities import model_step
from reqagent.config.loader import load_config
from reqagent.consolidation import brain as consolidation_brain
from reqagent.context import brain as context_brain
from reqagent.gateways.evidence_trail import EvidenceFirst
from reqagent.gateways.model_gateway import JSONAdapter

ROOT = Path(__file__).resolve().parents[2]
CONFIG = load_config(ROOT / "config")
ASKS_FOR_REASONING = re.compile(r"reasoning|thought|think|step by step", re.I)


def steps():
    for step in context_brain.SIGNATURES:
        yield step, context_brain.module(CONFIG, step)[0]
    for step in consolidation_brain.SIGNATURES:
        yield step, consolidation_brain.module(CONFIG, step)[0]
    for path in sorted((ROOT / "config" / "agents" / "templates").glob("*.yaml")):
        tpl = yaml.safe_load(path.read_text())
        yield path.stem, model_step.module(tpl, model_step.signature(tpl))


def shown(module) -> str:
    """Everything the model is told: the fields, the answer's structure and the step's instructions."""
    sig = module.predictors()[0].signature
    a = JSONAdapter()
    return a.format_field_description(sig) + a.format_field_structure(sig) + a.format_task_description(sig)


@pytest.mark.parametrize("step, module", list(steps()), ids=[s for s, _ in steps()])
def test_no_step_asks_the_model_for_its_reasoning(step, module):
    found = sorted({m.group(0).lower() for m in ASKS_FOR_REASONING.finditer(shown(module))})
    assert not found, f"{step} asks for: {found}"


def test_the_evidence_trail_comes_back_as_reasoning():
    class Ask(dspy.Signature):
        question: str = dspy.InputField()
        answer: str = dspy.OutputField()

    lm = DummyLM([{"evidence_trail": "1. part_1 says so", "answer": "yes"}], adapter=JSONAdapter())
    with dspy.context(lm=lm, adapter=JSONAdapter()):
        pred = EvidenceFirst(Ask)(question="Is it?")
    assert dict(pred) == {"reasoning": "1. part_1 says so", "answer": "yes"}
