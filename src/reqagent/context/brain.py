"""The Brain's two DSPy signatures: extract items (spec C4, once per window) and organise topics (spec C5, once per
run). Their instructions are prompt templates in configuration (config/templates/<name>@<version>.yaml); both use
`structured` reasoning, which is checked by code and never treated as evidence. Extract items is a ChainOfThought whose
reasoning field is the typed Reasoning; organise topics keeps its reasoning per topic (Topic.reasoning_steps), so it stays
a plain Predict: a top-level reasoning field would be a new output the checks and the mock model do not know."""
import dspy

from reqagent.gateways.evidence_trail import EvidenceFirst

from reqagent.config.loader import NeedDef
from reqagent.context.schemas import BrainWindow, CaseBrief, ItemSummary, PartResult, PassOneItem, Reasoning, Topic

ERRORS = "Problems found in your previous answer by the code checks; empty on the first try"


class ExtractItems(dspy.Signature):
    """Instructions come from the extract_items prompt template."""
    case_brief: CaseBrief = dspy.InputField()
    kinds: list[str] = dspy.InputField()
    need_catalogue: list[NeedDef] = dspy.InputField()
    window: BrainWindow = dspy.InputField()
    errors: list[str] = dspy.InputField(desc=ERRORS)
    part_results: list[PartResult] = dspy.OutputField()
    items: list[PassOneItem] = dspy.OutputField()


class OrganiseTopics(dspy.Signature):
    """Instructions come from the organise_topics prompt template."""
    case_brief: CaseBrief = dspy.InputField()
    need_catalogue: list[NeedDef] = dspy.InputField()
    seeded_topics: list[Topic] = dspy.InputField()
    items: list[ItemSummary] = dspy.InputField()
    errors: list[str] = dspy.InputField(desc=ERRORS)
    topics: list[Topic] = dspy.OutputField()
    noise_item_ids: list[str] = dspy.OutputField()


SIGNATURES = {"extract_items": ExtractItems, "organise_topics": OrganiseTopics}


def _version(template_id: str) -> tuple[int, ...]:
    return tuple(int(n) for n in template_id.rsplit("@", 1)[1].split("."))


def module(config, step: str) -> tuple[dspy.Module, str]:
    """The step's DSPy module with its template's instructions, and the template ID (name@version, the latest)."""
    template_id = max((k for k, t in config.templates.items() if t.get("step") == step), key=_version)
    sig = SIGNATURES[step].with_instructions(config.templates[template_id]["instructions"])
    if step == "extract_items":
        return EvidenceFirst(sig, Reasoning), template_id
    return dspy.Predict(sig), template_id
