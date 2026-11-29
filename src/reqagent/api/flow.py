"""The flow diagram: every box of the plan's node catalogue (§5), coloured from the event log, the step records and the
task records, and the arrows of the master sequence diagram (architecture-overview.md §3) between them.
A node's ID is also its span name and its step record's `component`, so the diagram, the traces and the records agree.
Holds IDs, statuses and counts only."""
from psycopg.rows import dict_row

from reqagent.observability.metrics import steps as command_steps
from reqagent.stores import records as rec

AGENTS = ("precedent", "live_system_verifier", "external_research")
SHELL = "task_intake working_context step_runner budget_meter checkpoint_store reply_builder reply_check result_writer trace_emitter"


# parts that work inside every run of their unit but write no step record of their own: they light up with the unit
WORKS_WITH = {**{f"memory.{m}": "context.case_loader" for m in ("working", "case", "configuration", "past_data", "policy_registry")},
              **{f"agent.{a}.{p}": f"agent.{a}.task_intake" for a in AGENTS
                 for p in ("step_runner", "budget_meter", "checkpoint_store", "trace_emitter")}}


def _x(prefix: str, names: str) -> list[str]:
    return [f"{prefix}.{n}" for n in names.split()]


# group or node ID -> (label, children). Top-level groups first, in reading order.
CATALOGUE: dict[str, tuple[str, list[str]]] = {
    "sources": ("Requirement sources", _x("sources", "upload folder email crm drive")),
    "ingestion": ("Ingestion", _x("ingestion", "gateway staging") + _x("ingestion.adapter", "text pdf office email chat audio video image zip")
                  + _x("ingestion", "to_buffer guardrails quarantine security_store token_vault package_store reject")),
    "orchestrator": ("Orchestrator", _x("orchestrator", "run_record case_record limits revision_plan organise_lock")),
    "context": ("Context", _x("context", "case_loader warm_up prepare extract_items organise_topics task_builder")
                + _x("memory", "working case configuration past_data policy_registry")),
    "agents": ("Agents", [f"agent.{a}" for a in AGENTS]),
    "consolidation": ("Consolidation", _x("consolidation", "intake requirement_drafter rationale_checks feedback_accounting critics "
                                                           "policy_check guardrails_check hold document_builder provenance completion")
                      + ["agent.policy"]),
    "review_publishing": ("Review and publishing", ["review.channel", "review.human", "guardrail.owner", "service.publisher",
                                                    "store.document_repository", "store.case_archive", "case_source_viewer"]),
    "capabilities": ("Capabilities", ["model_step", "retrieval", "live_system", "web_research", "policy_registry_read", "rules"]),
    "services": ("Shared services", _x("service", "model_gateway tool_gateway identity guardrails secrets")
                 + ["external.ticket_system", "external.public_web"]),
    **{f"agent.{a}": ("", _x(f"agent.{a}", SHELL)) for a in AGENTS},
    "model_step": ("Model step", _x("model_step", "prompt_builder model_call output_parser output_validator repair")),
    "retrieval": ("Retrieval", _x("retrieval", "query_builder keyword_search vector_search merge filter rerank pack") + ["index.case", "index.past_data"]),
    "live_system": ("Live system call", _x("live_system", "tool_resolver argument_builder tool_gateway_call connector normaliser content_check snapshot")),
    "web_research": ("Web research", _x("web_research", "search_request search allow_list_filter fetcher content_extractor page_check page_store")),
}
TOP = ["sources", "ingestion", "orchestrator", "context", "agents", "consolidation", "review_publishing", "capabilities", "services"]
LABELS = {"agent.precedent": "Precedent Agent", "agent.live_system_verifier": "Live System Verifier",
          "agent.external_research": "External Research Agent", "agent.policy": "Policy Agent", "review.human": "Human review",
          "guardrail.owner": "Class owner", "service.publisher": "Publisher", "service.guardrails": "Guardrails Service",
          "memory.case": "Case memory", "memory.working": "Working memory", "index.case": "Case index",
          "memory.configuration": "Configuration and tools",  # playbook, need catalogue, agent directory with each need's tools, glossary
          "index.past_data": "Past data index", "case_source_viewer": "Case source viewer", "policy_registry_read": "Policy registry read",
          "ingestion.to_buffer": "To-buffer", "store.case_archive": "Case archive", "store.document_repository": "Document repository"}

# The master sequence diagram's messages, as (from, to, message). "agents" stands for the agent the task is for.
ARROWS = [
    ("sources", "ingestion.gateway", "package_submission"),
    ("ingestion.package_store", "orchestrator", "package.ingested"),
    ("orchestrator", "context", "context.run"), ("context", "orchestrator", "context.completed"),
    ("orchestrator", "agents", "agent.run"), ("agents", "orchestrator", "agent.completed"),
    ("orchestrator", "consolidation", "consolidation.run"), ("consolidation", "orchestrator", "consolidation.held"),
    ("orchestrator", "guardrail.owner", "guardrail.review.request"), ("guardrail.owner", "orchestrator", "guardrail.review.decided"),
    ("orchestrator", "consolidation", "consolidation.resume"), ("consolidation", "orchestrator", "consolidation.completed"),
    ("orchestrator", "service.publisher", "publish.request"), ("service.publisher", "orchestrator", "publish.completed"),
    ("orchestrator", "review.human", "review.request"), ("review.human", "orchestrator", "review.decided"),
    ("orchestrator", "review.human", "revision.plan"), ("orchestrator", "context", "context.revise"),
    ("orchestrator", "context", "context.update"), ("context", "orchestrator", "context.updated"),
    ("orchestrator", "consolidation", "consolidation.finalize"),
    ("orchestrator", "store.case_archive", "archive.write"), ("store.case_archive", "orchestrator", "archive.written"),
]
TARGET = {m: t for f, t, m in ARROWS if f == "orchestrator"}  # command -> who it goes to
SOURCE = {m: f for f, t, m in ARROWS if t == "orchestrator"}  # event -> who sent it
SOURCE |= {"consolidation.failed": "consolidation", "context.failed": "context", "publish.failed": "service.publisher"}
STATUS = {"ok": "done", "failed": "failed", "held": "held", "skipped": "skipped", "running": "running"}
ACRONYMS = {"pdf": "PDF", "zip": "ZIP", "crm": "CRM"}
# a group shows its worst (highest) child; a file refused on purpose ("rejected") never turns its group amber or red
RANK = ["waiting", "skipped", "rejected", "done", "running", "partial", "held", "failed"]
ANSWERED = {"answered", "not_found", "needs_human"}  # a task closed with a reply consolidation uses


def label(node_id: str) -> str:
    if node_id in LABELS:
        return LABELS[node_id]
    if node_id in CATALOGUE and CATALOGUE[node_id][0]:
        return CATALOGUE[node_id][0]
    parts = node_id.split(".")
    last = ACRONYMS.get(parts[-1]) or parts[-1].replace("_", " ")
    text = last[0].upper() + last[1:]
    return f"{text} adapter" if len(parts) > 1 and parts[-2] == "adapter" else text


def _who(node: str, agent: str | None) -> str:
    return f"agent.{agent}" if node == "agents" and agent else node


def summary(type_: str, body: dict, *, agent: str | None = None) -> dict:
    """One event as the live stream sends it: its type, the box it touches and a status. No content."""
    if type_ in TARGET or "command" in body:
        return {"type": type_, "component": _who(TARGET.get(type_, "orchestrator"), agent), "status": "sent"}
    if type_ == "agent.completed":
        status = body.get("status") or "done"
    elif type_.endswith(".decided"):
        status = body.get("decision") or "decided"
    else:
        status = "failed" if type_.endswith(".failed") else "held" if type_ == "consolidation.held" else "ok"
    return {"type": type_, "component": _who(SOURCE.get(type_, "orchestrator"), agent), "status": status}


def _parents() -> dict[str, str]:
    return {child: group for group, (_, children) in CATALOGUE.items() for child in children}


def _worst(a: str, b: str) -> str:
    return max(a, b, key=RANK.index)


def graph(pool, case_id: str, pending: dict | None) -> dict:
    """{nodes: [{id, label, parent, status, calls, retries}], edges: [{id, source, target, message, status}]}."""
    parents = _parents()
    with pool.connection() as conn:
        records = conn.cursor(row_factory=dict_row).execute(
            "SELECT component, status, output->>'reason' AS reason FROM app.step_io WHERE case_id = %s ORDER BY step_io_id",
            (case_id,)).fetchall()
    events = rec.events_since(pool, case_id, 0)
    commands = command_steps(events)
    case = rec.get_case(pool, case_id) or {}
    tasks = rec.tasks_for_case(pool, case_id)

    nodes = {n: {"id": n, "label": label(n), "parent": parents.get(n), "status": "waiting", "calls": 0, "retries": 0}
             for n in [*CATALOGUE, *parents]}

    def mark(node_id: str, status: str, calls: int = 0, retries: int = 0) -> None:
        if node_id not in nodes:  # recorded but not in the catalogue (an agent's plan step, a rule): joins its nearest parent
            parent = next((p for p in sorted(nodes, key=len, reverse=True) if node_id.startswith(p + ".")), None)
            nodes[node_id] = {"id": node_id, "label": label(node_id), "parent": parent, "status": "waiting", "calls": 0, "retries": 0}
        n = nodes[node_id]
        n["status"] = status  # the latest record decides
        n["calls"] += calls
        n["retries"] += retries

    for r in records:  # an adapter refusing an unsafe or unreadable file is the guard working, not a failure
        rejected = r["status"] == "failed" and r["component"].startswith("ingestion.adapter.") and r["reason"] in ("unsafe_content", "unreadable")
        mark(r["component"], "rejected" if rejected else STATUS.get(r["status"], "done"), calls=1)
    for c in commands:  # each command to a layer or person, and whether its reply came
        target = _who(TARGET.get(c["step"], "orchestrator"), c["agent"])
        status = {"open": "held" if target == "guardrail.owner" else "running", "failed": "failed", "held": "held"}.get(c["status"], "done")
        mark(target, status, calls=1, retries=c["retries"])
    if pending:
        mark("review.human" if pending.get("kind") == "review" else "guardrail.owner", "running")
    if case:
        state = case["state"]
        mark("orchestrator", "failed" if state == "failed" else "done" if state in ("done", "closed") else "running")
        mark("orchestrator.case_record", "done")
        if rec.runs_for_case(pool, case_id):
            mark("orchestrator.run_record", "done")
        if case.get("organise_lock"):
            mark("orchestrator.organise_lock", "running")

    for node_id, unit in WORKS_WITH.items():
        if nodes[node_id]["status"] == "waiting" and nodes[unit]["status"] not in ("waiting", "skipped"):
            nodes[node_id]["status"] = "done"  # used by the unit's run; no count, since it records no run of its own

    def roll_up(node_id: str) -> str:  # a group shows the worst of itself and its children
        n = nodes[node_id]
        for child in [c for c in nodes.values() if c["parent"] == node_id]:
            n["status"] = _worst(n["status"], roll_up(child["id"]))
        return n["status"]

    for top in TOP:
        roll_up(top)

    # Tasks decide the agents' colours: red when every task failed, amber ("partial") when some failed among answered
    # ones, since consolidation still runs on the answers (§4.5) and only the failed tasks' requirements are unverified.
    states: dict[str, set[str]] = {}
    for t in tasks:
        states.setdefault(f"agent.{t['agent']}", set()).add(t["state"])
    for node_id, seen in states.items():
        if "failed" in seen:
            nodes[node_id]["status"] = "partial" if seen & ANSWERED else "failed"
    agents = [nodes[f"agent.{a}"]["status"] for a in AGENTS]
    worst = max(agents, key=RANK.index)
    nodes["agents"]["status"] = "partial" if worst == "failed" and {"done", "partial"} & set(agents) else worst

    edges = []
    seen_types = {e["type"] for e in events}
    for frm, to, message in ARROWS:
        for agent in AGENTS if "agents" in (frm, to) else (None,):
            source, target = _who(frm, agent), _who(to, agent)
            mine = [c for c in commands if agent is None or c["agent"] == agent]
            if message in TARGET:
                sent = [c for c in mine if c["step"] == message]
                status = "active" if any(c["status"] == "open" for c in sent) else "done" if sent else "waiting"
            elif agent:
                status = "done" if any(c["step"] == "agent.run" and c["status"] != "open" for c in mine) else "waiting"
            elif message == "package_submission":
                status = "done" if any(r["component"].startswith("ingestion.") for r in records) else "waiting"
            else:
                status = "done" if message in seen_types else "waiting"
            edges.append({"id": f"{source}>{target}:{message}", "source": source, "target": target, "message": message, "status": status})
    return {"nodes": list(nodes.values()), "edges": edges}
