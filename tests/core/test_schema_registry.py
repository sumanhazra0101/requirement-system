"""Envelope, schema registry and the spec's worked examples (plan Task 1.2)."""
import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from reqagent.core import schema_registry as reg
from reqagent.core.envelope import Command, Envelope, Strict

SPECS = {  # spec file -> worked JSON examples it holds
    "architecture-overview.md": 25,
    "ingestion-layer-spec.md": 17,
    "context-layer-spec.md": 34,
    "multi-agent-layer-spec.md": 71,
    "consolidation-layer-spec.md": 27,
}
SCHEMA_TASK = {"architecture-overview.md": "O.0", "ingestion-layer-spec.md": "6.0", "context-layer-spec.md": "7.0",
               "multi-agent-layer-spec.md": "A.1", "consolidation-layer-spec.md": "10.0"}
DONE: set[str] = {"architecture-overview.md", "ingestion-layer-spec.md", "context-layer-spec.md", "multi-agent-layer-spec.md", "consolidation-layer-spec.md"}  # each schema task adds its spec file here when it claims every example


def test_envelope_round_trip():
    env = Envelope(schema="reqagent.test/1.0", message_id="msg-d3a90b51", trace_id="tr-4f1c2a9e",
                   package_id="pkg-2026-10-15-0007", case_id="RC-2026-0142", produced_by="orchestrator@1.0.0",
                   produced_at=datetime(2026, 10, 15, 9, 14, 3, tzinfo=timezone.utc), body={"x": 1})
    assert Envelope.model_validate_json(env.model_dump_json()) == env


def test_commands_carry_attempt_and_deadline():
    # Several of the master's own examples omit the deadline, so the schema accepts it missing;
    # the orchestrator always sets one when it sends a command (§4.4), checked in plan task O.4.
    class Run(Command):
        command: str

    cmd = Run(command="context.run", deadline="2026-10-15T10:14:02Z")
    assert cmd.attempt == 1 and "attempt" in cmd.model_dump() and cmd.deadline is not None
    assert Run(command="context.run").deadline is None


def test_unknown_field_rejected():
    class Thing(Strict):
        a: int

    with pytest.raises(ValidationError):
        Thing(a=1, b=2)


def test_registered_model_exports_json_schema(tmp_path):
    @reg.spec_schema("reqagent.test.thing/1.0", "architecture-overview.md §3")
    class Thing(Strict):
        a: int

    reg.export(tmp_path)
    exported = json.loads((tmp_path / "reqagent.test.thing-1.0.json").read_text())
    assert exported["properties"]["a"]["type"] == "integer"
    assert reg.REGISTRY["reqagent.test.thing/1.0"].spec_ref == "architecture-overview.md §3"
    del reg.REGISTRY["reqagent.test.thing/1.0"]


def test_extractor_finds_174_valid_examples():
    found = reg.spec_examples()
    assert {f: sum(1 for e in found if e.file == f) for f in SPECS} == SPECS
    assert len({e.ref for e in found}) == 174  # every example has a unique, stable reference


@pytest.mark.parametrize("spec", [
    pytest.param(s, marks=[] if s in DONE else pytest.mark.xfail(strict=True, reason=f"claimed by schema task {SCHEMA_TASK[s]}"))
    for s in SPECS
])
def test_examples_claimed(spec):
    report = reg.check(spec)
    assert report.unclaimed == [] and report.invalid == [], report
