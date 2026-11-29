"""Registry of every schema, each tied to the spec section it comes from, and the check of the
spec files' worked JSON examples against them (`reqagent schemas --check <spec file>`)."""
import importlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs"
CLAIMS = ROOT / "schemas" / "claims.yaml"
SPEC_FILES = ["architecture-overview.md", "ingestion-layer-spec.md", "context-layer-spec.md",
              "multi-agent-layer-spec.md", "consolidation-layer-spec.md"]
SCHEMA_MODULES: list[str] = ["reqagent.core.messages", "reqagent.ingestion.schemas", "reqagent.context.schemas", "reqagent.agents.schemas", "reqagent.capabilities.schemas", "reqagent.consolidation.schemas", "reqagent.knowledge.schemas", "reqagent.publishing.schemas", "reqagent.review.schemas"]  # modules that register schemas; each schema task adds its own


@dataclass(frozen=True)
class Registered:
    name: str
    spec_ref: str
    model: type


REGISTRY: dict[str, Registered] = {}


def spec_schema(name: str, spec_ref: str):
    """Register a model under its schema name (e.g. "reqagent.orch.context_run/1.0")."""
    def wrap(model):
        if name in REGISTRY and REGISTRY[name].model is not model:
            raise ValueError(f"schema {name} registered twice")
        REGISTRY[name] = Registered(name, spec_ref, model)
        return model
    return wrap


def load_all() -> None:
    for module in SCHEMA_MODULES:
        importlib.import_module(module)


def export(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, r in REGISTRY.items():
        (out_dir / f"{name.replace('/', '-')}.json").write_text(json.dumps(r.model.model_json_schema(), indent=2) + "\n")


@dataclass(frozen=True)
class Example:
    file: str
    heading: str
    n: int  # position under its heading, from 1
    line: int
    data: object

    @property
    def ref(self) -> str:
        return f"{self.file}#{self.heading}#{self.n}"


def spec_examples(files=SPEC_FILES) -> list[Example]:
    found = []
    for f in files:
        heading, counts = "", {}
        lines = (DOCS / f).read_text().splitlines()
        i = 0
        while i < len(lines):
            if re.match(r"#{2,4} ", lines[i]):
                heading = lines[i].lstrip("#").strip()
            if lines[i].strip() == "```json":
                start = i
                i += 1
                body = []
                while lines[i].strip() != "```":
                    body.append(lines[i])
                    i += 1
                counts[heading] = counts.get(heading, 0) + 1
                found.append(Example(f, heading, counts[heading], start + 1, json.loads("\n".join(body))))
            i += 1
    return found


@dataclass
class Report:
    spec: str
    claimed: int = 0
    skipped: int = 0
    unclaimed: list[str] = field(default_factory=list)
    invalid: list[str] = field(default_factory=list)


def _placeholders(data, path=()):
    """Locations of placeholder strings such as "…the T4 agent_task body, unchanged…"."""
    if isinstance(data, str) and data.startswith("…") and data.endswith("…"):
        yield path
    elif isinstance(data, dict):
        for k, v in data.items():
            yield from _placeholders(v, path + (k,))
    elif isinstance(data, list):
        for i, v in enumerate(data):
            yield from _placeholders(v, path + (i,))


def _validate(name: str, data) -> None:
    """Validate an example. A placeholder stands for a body written out elsewhere in the specs, where it is
    checked, so errors at a placeholder's location are ignored here."""
    from pydantic import ValidationError

    from reqagent.core.envelope import Envelope

    model = REGISTRY[name].model
    if isinstance(data, dict) and {"schema", "body"} <= data.keys():
        Envelope.model_validate(data)
        data = data["body"]
    holes = list(_placeholders(data))
    try:
        model.model_validate(data)
    except ValidationError as e:
        real = [err for err in e.errors() if not any(tuple(err["loc"][:len(h)]) == h for h in holes)]
        if real:
            raise ValueError("; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in real[:3])) from None


def check(spec: str) -> Report:
    load_all()
    claims = (yaml.safe_load(CLAIMS.read_text()) or {}) if CLAIMS.exists() else {}
    report = Report(spec)
    for ex in spec_examples([spec]):
        claim = claims.get(ex.ref)
        if claim is None:
            report.unclaimed.append(f"line {ex.line}: {ex.ref}")
        elif isinstance(claim, dict) and "skip" in claim:
            report.skipped += 1
        else:
            try:
                _validate(claim, ex.data)
                report.claimed += 1
            except Exception as e:  # noqa: BLE001 - report every failure, keep checking
                report.invalid.append(f"line {ex.line}: {ex.ref} -> {claim}: {str(e).splitlines()[0]}")
    return report
