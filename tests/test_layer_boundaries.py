"""Layers meet only through the orchestrator's messages: no layer reads the orchestrator's own records."""
import re
from pathlib import Path

import pytest

LAYERS = ["ingestion", "guardrails", "context", "agents", "capabilities", "identity", "gateways", "consolidation", "knowledge", "publishing", "review"]
ORCHESTRATOR_RECORDS = re.compile(
    r"\bapp\.(cases|runs|tasks|events|failures|transitions)\b|\blanggraph\."
    r"|\brecords\.(get_case|create_case|runs_for_case|get_run|add_run|tasks_for_case|get_task|upsert_task|set_task_state"
    r"|events_since|get_event|append_event|failures|get_failure|record_failure|transitions)\(")


@pytest.mark.parametrize("layer", LAYERS)
def test_layer_never_reads_the_orchestrators_records(layer):
    root = Path("src/reqagent") / layer
    hits = [f"{p}:{n}: {line.strip()}" for p in sorted(root.rglob("*.py")) if root.exists()
            for n, line in enumerate(p.read_text().splitlines(), 1) if ORCHESTRATOR_RECORDS.search(line) and not line.strip().startswith("#")]
    assert hits == []
