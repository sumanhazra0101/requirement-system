"""Agent definitions, prompt templates and capability settings in configuration, and the definition check
(multi-agent-layer-spec.md §3, §2.11.5; plan Task A.4).

config/agents/<agent_id>.yaml   one definition per agent
config/agents/templates/*.yaml  prompt templates, by name@version
config/agents/capabilities/settings.yaml  live system patterns, tool pins, retrieval and web settings
config/agents/evals/<agent_id>.yaml  golden set items"""
from pathlib import Path

import yaml

from reqagent.agents.schemas import RESULT_MODELS, AgentDefinition, GoldenItem
from reqagent.capabilities.base import INTERNAL_CALLS, CapabilityRegistry
from reqagent.capabilities.rules import BadPath, condition, resolve
from reqagent.identity.grants import ROLE_PERMISSIONS, agent_identity

AGENTS = Path(__file__).resolve().parents[3] / "config" / "agents"


def _yaml(p: Path):
    return yaml.safe_load(p.read_text())


def load_definition(agent_id: str, root: Path = AGENTS) -> AgentDefinition:
    return AgentDefinition.model_validate(_yaml(root / f"{agent_id}.yaml"))


def load_templates(root: Path = AGENTS) -> dict[str, dict]:
    return {f"{t['name']}@{t['version']}": t for t in map(_yaml, sorted((root / "templates").glob("*.yaml")))}


def load_settings(root: Path = AGENTS) -> dict:
    p = root / "capabilities" / "settings.yaml"
    return _yaml(p) if p.exists() else {}


def golden_items(golden_set: str, dirs=(AGENTS / "evals",)) -> list[GoldenItem]:
    """evalset:<name>@<n> -> the items in <dir>/<name>.yaml."""
    name = golden_set.removeprefix("evalset:").split("@")[0]
    for d in dirs:
        p = Path(d) / f"{name}.yaml"
        if p.exists():
            return [GoldenItem.model_validate(i) for i in _yaml(p)]
    return []


WRITE_WORDS = ("writer", "write", "editor", "admin", "owner")


def validate_definition(d: AgentDefinition, registry: CapabilityRegistry, *, templates: dict, eval_dirs=(AGENTS / "evals",)) -> list[str]:
    """Problems with a definition, beyond its schema; empty when it may be registered."""
    problems = []
    calls = registry.calls()
    if d.identity != agent_identity(d.agent_id):
        problems.append(f"identity must be {agent_identity(d.agent_id)}")
    if not d.owner:
        problems.append("no owner: a person with the agent_owner role")
    for role in d.roles:
        if role not in ROLE_PERMISSIONS:
            kind = "write role, refused by design" if any(w in role for w in WRITE_WORDS) else "unknown role"
            problems.append(f"{role}: {kind}")
    if "role:task_runner" not in d.roles:
        problems.append("every agent needs role:task_runner")
    if "role:live_system_reader" in d.roles and not d.live_systems:
        problems.append("role:live_system_reader needs the live systems it may read")
    if unknown := sorted(set(d.capabilities) - registry.capabilities()):
        problems.append(f"unknown capabilities {unknown}")
    if d.reply_schema not in RESULT_MODELS:
        problems.append(f"unknown reply_schema {d.reply_schema}")
    for tool in d.tools:
        cap = calls.get(tool)
        if cap is None or tool in INTERNAL_CALLS:
            problems.append(f"tool {tool} is not a capability call name")
        elif cap.capability not in d.capabilities:
            problems.append(f"tool {tool} needs the capability {cap.capability}")
    granted = {res for r in d.roles for a, res, _ in ROLE_PERMISSIONS.get(r, []) if a == "call"}
    seen: list[str] = []
    for step in d.plan:
        call = step.call or ("model.run" if step.prompt else "rules.check")
        cap = calls.get(call)
        if cap is None:
            problems.append(f"{step.step_id}: unknown call {call}")
        elif cap.capability != step.capability or step.capability not in d.capabilities:
            problems.append(f"{step.step_id}: {call} is the {cap.capability} capability, not {step.capability} in the definition")
        if call not in INTERNAL_CALLS and call not in d.tools:
            problems.append(f"{step.step_id}: {call} is not in the definition's tools")
        if f"capability:{call}" not in granted:
            problems.append(f"{step.step_id}: no role in the definition may call {call}")
        if step.prompt:
            tpl = templates.get(step.prompt)
            if tpl is None:
                problems.append(f"{step.step_id}: no prompt template {step.prompt}")
            elif step.reasoning and step.reasoning.mode != tpl["reasoning"]["mode"]:
                problems.append(f"{step.step_id}: reasoning mode {step.reasoning.mode} is not the template's {tpl['reasoning']['mode']}")
        scope = {"working_context": {}, "evidence_ids": [], "this": {}, "item": {}, "task": {}} | {s: {} for s in seen}
        try:  # a step reads only the working context and earlier steps (§3)
            resolve(step.input_from, scope)
            if step.for_each:
                resolve(step.for_each, scope)
            for cond in (step.skip_if, step.repeat_if):
                if cond:
                    condition(cond, scope | {step.step_id: {}})
            if isinstance(step.on_repeat, dict) and step.on_repeat.get("back_to") not in (None, *seen):
                problems.append(f"{step.step_id}: on_repeat goes back to a step that is not earlier")
        except BadPath as e:
            problems.append(f"{step.step_id}: {e}")
        seen.append(step.step_id)
    if d.evals is None:
        problems.append("no eval suite")
    elif not golden_items(d.evals.golden_set, eval_dirs):
        problems.append(f"eval suite {d.evals.golden_set} has no items")
    return problems
