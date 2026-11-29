"""Load and validate the system configuration, the policy registry and the demo people."""
import hashlib
from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, model_validator


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _yaml(path: Path):
    return yaml.safe_load(path.read_text())


# --- System configuration (config/) ------------------------------------------
class PlaybookSettings(Model):
    brief_max_items: int
    window_max_parts: int
    window_context_parts: int
    confidence_threshold: float


class Playbook(Model):
    id: str
    reading_order: list[str]
    kinds: list[str]
    requirement_types: list[str]
    fields_allowed: list[str]
    settings: PlaybookSettings


class NeedDef(Model):
    need: str
    description: str
    copied_inputs: list[str]


class DirectoryEntry(Model):
    need: str
    handled_by: str | None
    copied_inputs: list[str]
    question_template: str | None = None
    evidence_limits: dict[str, int] | None = None
    tools: list[str] = []


class Needs(Model):
    id: str
    catalogue: list[NeedDef]
    directory: list[DirectoryEntry]

    def handled_by(self, need: str) -> str | None:
        return next(d.handled_by for d in self.directory if d.need == need)


class Glossary(Model):
    glossary: str
    product_area: str
    terms: list[dict[str, str]]


class Rule(Model):
    id: str
    pattern: str | None


class Signals(Model):
    signal_rules: list[Rule]
    filler_rules: list[Rule]


class Thresholds(Model):
    context_run_deadline_minutes: float
    consolidation_deadline_minutes: float
    context_update_deadline_minutes: float
    image_megapixels: int
    zip_ratio: int
    chars_per_kb: dict[str, int]
    injection_cutoff: float
    low_confidence: float
    search_max_results: int
    search_max_tokens: int
    calls_per_second_per_system: int
    backoff_seconds: list[float]
    hold_timeout_hours: int


class CaseLimits(Model):
    review_rounds: int
    parallel_runs: int
    model_calls: int
    tool_calls: int


class RoundLimits(Model):
    tasks: int


class TaskLimits(Model):
    attempts: int
    deadline_minutes: dict[str, float]


class ReviewLimits(Model):
    reminder_days: int
    escalate_days: int
    escalate_to: str


class AgentLimits(Model):
    loops: dict[str, int]
    model_calls: dict[str, int]
    tool_calls_per_tool: int


class ToolLimits(Model):
    timeout_seconds: int
    retries: int


class Limits(Model):
    case: CaseLimits
    round: RoundLimits
    task: TaskLimits
    review: ReviewLimits
    agent: AgentLimits
    tool: ToolLimits
    thresholds: Thresholds


class FeedbackRule(Model):
    action: Literal["consolidate_only", "rerun_task", "revise_context"]
    starts_brain: bool
    rerun_agents: list[str] = []  # rerun_task: the agents whose facts go out of date (a requirement with none re-runs all)


class StoppingClass(Model):
    owner_role: str


class Configuration(Model):
    release: str
    version: str  # content hash: changes whenever any configuration file changes
    playbook: Playbook
    needs: Needs
    glossaries: list[Glossary]
    signals: Signals
    limits: Limits
    feedback_types: dict[str, FeedbackRule]
    stopping_classes: dict[str, StoppingClass]
    channels: dict[str, list[dict[str, str]]]
    allow_lists: dict[str, list[str]]
    connectors: dict[str, dict]
    vague_terms: list[str]
    retention: dict[str, int | str | None]
    models: dict
    templates: dict[str, dict] = {}  # prompt templates, from config/templates/
    agents: dict[str, dict] = {}  # agent definitions, from config/agents/ (validated by the agent registry)


def _dir(root: Path, name: str) -> dict[str, dict]:
    d = root / name
    return {p.stem: _yaml(p) for p in sorted(d.glob("*.yaml"))} if d.is_dir() else {}


def load_config(root: Path) -> Configuration:
    root = Path(root)
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.name != "people.yaml")
    digest = hashlib.sha256(b"".join(p.relative_to(root).as_posix().encode() + p.read_bytes() for p in files))
    y = lambda name: _yaml(root / f"{name}.yaml")  # noqa: E731
    return Configuration(
        release=(root / "VERSION").read_text().strip(),
        version=digest.hexdigest()[:12],
        playbook=y("playbook"),
        needs=y("needs"),
        glossaries=y("glossary")["glossaries"],
        signals=y("signals"),
        limits=y("limits"),
        feedback_types=y("feedback_types"),
        stopping_classes=y("stopping_classes"),
        channels=y("channels"),
        allow_lists=y("allow_lists"),
        connectors=y("connectors"),
        vague_terms=y("vague_terms")["terms"],
        retention=y("retention"),
        models=y("models"),
        templates=_dir(root, "templates"),
        agents=_dir(root, "agents"),
    )


# --- Policy registry (architecture-overview.md §5.1–5.2) ---------------------
class PolicyCheck(Model):
    type: Literal["numeric_limit", "allowed_values", "forbidden_values", "text"]
    field: str | None = None
    max: float | None = None
    min: float | None = None
    values: list[str] | None = None

    @model_validator(mode="after")
    def _rule_complete(self):  # GAP-024: a rule-type policy needs its field and values
        if self.type != "text" and not self.field:
            raise ValueError(f"{self.type} policy needs a field")
        if self.type == "numeric_limit" and self.max is None and self.min is None:
            raise ValueError("numeric_limit needs max or min")
        if self.type in ("allowed_values", "forbidden_values") and not self.values:
            raise ValueError(f"{self.type} needs values")
        return self


class Policy(Model):
    policy_id: str
    version: str
    kind: Literal["commercial", "security", "compliance", "data_handling", "product", "delivery"]
    title: str
    statement: str
    scope: dict[str, list[str]]
    check: PolicyCheck
    exception: dict | None = None
    owner: str
    effective_from: date


class PolicyRegistry:
    """Read-only. Every version is kept."""

    def __init__(self, policies: list[Policy]):
        self._by_key = {(p.policy_id, p.version): p for p in policies}

    def get(self, policy_id: str, version: str) -> Policy:
        return self._by_key[(policy_id, version)]

    def active(self, policy_id: str, on: date) -> Policy:
        live = [p for (pid, _), p in self._by_key.items() if pid == policy_id and p.effective_from <= on]
        return max(live, key=lambda p: p.effective_from)

    def all(self) -> list[Policy]:
        return list(self._by_key.values())


def load_policies(root: Path) -> PolicyRegistry:
    return PolicyRegistry([Policy.model_validate(_yaml(p)) for p in sorted(Path(root).glob("*.yaml"))])


# --- People (plan GAP-001) ---------------------------------------------------
class Person(Model):
    person_id: str
    name: str
    roles: list[str]


def load_people(path: Path) -> dict[str, Person]:
    return {p["person_id"]: Person.model_validate(p) for p in _yaml(Path(path))}
