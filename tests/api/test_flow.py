"""The flow diagram's nodes and edges: the plan's node catalogue (§5) and the master sequence diagram's arrows."""
import re
from pathlib import Path

from reqagent.api import flow
from tests.api import fixture_case as fx
from tests.conformance.spec_model import arrows

PLAN = Path(__file__).resolve().parents[2] / "plans" / "2026-11-29-implementation-plan.md"


def _catalogue_ids() -> set[str]:
    """Every node ID in the plan's §5 table, with `a.{b,c}` expanded and placeholders (`<id>`, `<operation>`) left out."""
    text = PLAN.read_text()
    section = text[text.index("## 5. Flow-diagram node catalogue"):text.index("## 6. Data model")]
    out = set()
    for row in section.splitlines():
        if not row.startswith("| ") or row.startswith("| Group") or "observability." in row:
            continue
        for code in re.findall(r"`([^`]+)`", row):
            if "<" in code:
                continue
            if m := re.fullmatch(r"([\w.]*)\{([\w,]+)\}", code):
                out |= {m[1] + x for x in m[2].split(",")}
            elif code.startswith("."):
                continue
            else:
                out.add(code)
    return out


def test_graph_has_every_catalogue_node(system):
    nodes = {n["id"] for n in flow.graph(system.pool, fx.CASE, None)["nodes"]}
    expected = _catalogue_ids()
    assert len(expected) > 90
    assert expected <= nodes, sorted(expected - nodes)
    for agent in ("precedent", "live_system_verifier", "external_research"):  # each agent expands into its shell
        assert f"agent.{agent}.step_runner" in nodes


def test_every_master_arrow_has_an_edge():
    messages = {m for _, _, m in flow.ARROWS}
    assert {a.message for a in arrows()} <= messages


def test_no_spec_labels_in_the_diagram(system):
    g = flow.graph(system.pool, fx.CASE, None)
    for n in g["nodes"]:
        assert not re.search(r"\b[A-Z]{1,2}\d+\b", n["label"]), n["label"]


def test_statuses_follow_the_event_log_and_step_records(system):
    g = flow.graph(system.pool, fx.CASE, fx.PENDING)
    status = {n["id"]: n["status"] for n in g["nodes"]}
    assert status["ingestion.gateway"] == "done"
    assert status["ingestion.adapter.text"] == "done"
    assert status["ingestion.adapter.pdf"] == "waiting"
    assert status["context.case_loader"] == "done"
    assert status["agent.precedent"] == "done"
    assert status["agent.external_research"] == "failed"
    assert status["agents"] == "partial"  # amber: one task failed among answered ones, which consolidation still uses
    assert status["review.human"] == "running"  # the review is open
    assert status["store.case_archive"] == "waiting"
    edges = {(e["target"], e["message"]): e["status"] for e in g["edges"]}
    assert edges[("review.human", "review.request")] == "active"  # sent, no decision yet
    assert edges[("context", "context.run")] == "done"
    assert edges[("agent.precedent", "agent.run")] == "done"
    assert edges[("store.case_archive", "archive.write")] == "waiting"


def test_node_counts(system):
    g = flow.graph(system.pool, fx.CASE, None)
    n = {n["id"]: n for n in g["nodes"]}
    assert n["agent.precedent"]["calls"] == 1 and n["agent.precedent"]["retries"] == 0
    assert n["ingestion.gateway"]["calls"] == 1


def test_recorded_component_not_in_catalogue_joins_its_parent(system):
    from reqagent.stores import records as rec

    rec.record_step(system.pool, fx.CASE, fx.RUN, 1, "agent.precedent.step.find_similar", input_={}, output={}, status="ok")
    n = {n["id"]: n for n in flow.graph(system.pool, fx.CASE, None)["nodes"]}
    assert n["agent.precedent.step.find_similar"]["parent"] == "agent.precedent"
    assert n["agent.precedent.step.find_similar"]["label"] == "Find similar"


def test_event_summary_has_ids_and_status_only():
    s = flow.summary("agent.completed", {"agent": "x", "task_id": "t", "status": "failed", "text": "secret"}, agent="precedent")
    assert s == {"type": "agent.completed", "component": "agent.precedent", "status": "failed"}


def _task_states(system, states: dict[str, str]):
    from reqagent.stores import records as rec

    for task, state in states.items():
        agent = next(a for a, t in fx.TASKS.items() if t == task) if task in fx.TASKS.values() else "live_system_verifier"
        if task not in fx.TASKS.values():
            rec.upsert_task(system.pool, task, fx.RUN, fx.CASE, agent=agent, depends_on=[], state="ready")
        if state == "failed":
            rec.record_failure(system.pool, fx.CASE, fx.RUN, task, step="agents", reason="tool_unavailable", detail="down", checkpoint=None)
        else:
            rec.set_task_state(system.pool, task, state)
    return {n["id"]: n["status"] for n in flow.graph(system.pool, fx.CASE, None)["nodes"]}


def test_a_group_is_red_only_when_all_its_tasks_failed(system):
    status = _task_states(system, {fx.TASKS["precedent"]: "failed", fx.TASKS["live_system_verifier"]: "failed"})
    assert [status[f"agent.{a}"] for a in flow.AGENTS] == ["failed"] * 3 and status["agents"] == "failed"


def test_an_agent_with_some_failed_tasks_among_answered_ones_is_amber(system):
    from reqagent.core import ids

    second = ids.task_id(fx.CASE, "live_system_verifier", 2)
    status = _task_states(system, {second: "failed"})
    assert status["agent.live_system_verifier"] == "partial" and status["agent.external_research"] == "failed"
    assert status["agents"] == "partial"


def test_a_file_rejected_by_its_adapter_is_amber_not_a_failure(system):
    from reqagent.stores import records as rec

    # the macro spreadsheet is refused on purpose: the box says "rejected", and the Ingestion group stays green
    rec.record_step(system.pool, fx.CASE, fx.RUN, 1, "ingestion.adapter.office", input_={}, status="failed",
                    output={"reason": "unsafe_content", "file_name": "pricing_calc.xlsm", "detail": "VBA project found"})
    status = {n["id"]: n["status"] for n in flow.graph(system.pool, fx.CASE, None)["nodes"]}
    assert status["ingestion.adapter.office"] == "rejected"
    assert status["ingestion"] == "done"


def test_parts_that_work_inside_every_run_light_up_with_it(system):
    """The context stores and an agent's shell parts write no step record of their own; they are used whenever their
    unit runs, so they light up with it. A part that is used only sometimes (an unused file adapter) stays waiting."""
    from reqagent.stores import records as rec

    rec.record_step(system.pool, fx.CASE, fx.RUN, 1, "agent.precedent.task_intake", input_={}, output={}, status="ok")
    status = {n["id"]: n["status"] for n in flow.graph(system.pool, fx.CASE, None)["nodes"]}
    assert status["context.case_loader"] == "done"
    assert all(status[f"memory.{m}"] == "done" for m in ("working", "case", "configuration", "past_data", "policy_registry"))
    assert all(status[f"agent.precedent.{p}"] == "done" for p in ("step_runner", "budget_meter", "checkpoint_store", "trace_emitter"))
    assert status["ingestion.adapter.pdf"] == "waiting"
