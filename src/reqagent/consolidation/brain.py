"""The consolidation layer's two DSPy signatures: the requirement drafter (spec K2, one call per topic) and the critic
(spec K5, one call per round). Their instructions are prompt templates in configuration
(config/templates/requirement_draft@1.0.0.yaml, critic_review@1.0.0.yaml); both use `structured` reasoning, which is
checked by code and never treated as evidence. Each runs as dspy.ChainOfThought with that typed reasoning as its rationale
field, so the model reasons first; the signatures declare only the answer."""
from typing import Literal

import dspy
from pydantic import AliasChoices, Field

from reqagent.gateways.evidence_trail import EvidenceFirst

from reqagent.capabilities.schemas import Reasoning
from reqagent.consolidation.schemas import ContextNote, CriticCheck, DraftInput, IntakeTopic, Requirement
from reqagent.core.envelope import Strict

ERRORS = "Problems found in your previous answer by the code checks; empty on the first try"


class ModelFinding(Strict):
    """A critic finding as the model writes it; code gives it its ID."""
    check: CriticCheck
    req_id: str | None = None
    req_ids: list[str] | None = None
    severity: Literal["minor", "major"]
    fixable: bool
    note: str
    reasoning_steps: list[int] = Field([], validation_alias=AliasChoices("evidence_notes", "reasoning_steps"))


class DraftRequirements(dspy.Signature):
    """Instructions come from the requirement_draft prompt template."""
    draft_input: DraftInput = dspy.InputField()
    requirements: list[Requirement] = dspy.OutputField()
    context_notes: list[ContextNote] = dspy.OutputField()


class CritiqueRequirements(dspy.Signature):
    """Instructions come from the critic_review prompt template."""
    requirements: list[Requirement] = dspy.InputField()
    topics: list[IntakeTopic] = dspy.InputField()
    open_questions: list[str] = dspy.InputField()
    errors: list[str] = dspy.InputField(desc=ERRORS)
    findings: list[ModelFinding] = dspy.OutputField()


SIGNATURES = {"draft_requirements": DraftRequirements, "critique_requirements": CritiqueRequirements}


def _version(template_id: str) -> tuple[int, ...]:
    return tuple(int(n) for n in template_id.rsplit("@", 1)[1].split("."))


def module(config, step: str) -> tuple[EvidenceFirst, str]:
    """The step's DSPy module with its template's instructions, and the template ID (name@version, the latest)."""
    template_id = max((k for k, t in config.templates.items() if t.get("step") == step), key=_version)
    sig = SIGNATURES[step].with_instructions(config.templates[template_id]["instructions"])
    return EvidenceFirst(sig, Reasoning), template_id
