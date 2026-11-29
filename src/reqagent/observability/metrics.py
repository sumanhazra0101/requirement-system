"""Per-step run metrics for a case: latency, model usage, tool calls, cost and failures, per step, run and case
(plan Task 4.1; architecture-overview.md §6.2, multi-agent-layer-spec.md §9). Cost is a plan addition
(config/model_prices.yaml).

Built only from shared records, never a layer's own tables:
- the event log: a step is one command and the reply that ends it (start, end, attempts, status, the reply's usage);
- app.failures: the reason code of each failed attempt;
- context step records: the Brain's model calls and repairs (context.completed reports no usage);
- the model gateway's spans in the case trace, when given: tokens, models and so cost. No Postgres record holds tokens.
Time waiting on people (review and Guardrails review requests) is kept apart from working time.
Holds IDs, statuses, counts, durations and money only."""
from datetime import UTC, datetime

from psycopg.rows import dict_row

from reqagent.observability.prices import cost, load_prices
from reqagent.stores import records as rec

_CONSOLIDATION = ("consolidation.completed", "consolidation.held", "consolidation.failed")
ENDS = {  # command -> the replies that end it
    "context.run": ("context.completed", "context.failed"),
    "context.revise": ("context.completed", "context.failed"),
    "context.update": ("context.updated",),
    "agent.run": ("agent.completed",),
    "consolidation.run": _CONSOLIDATION,
    "consolidation.resume": _CONSOLIDATION,
    "consolidation.finalize": ("consolidation.completed", "consolidation.failed"),
    "guardrail.review.request": ("guardrail.review.decided",),
    "review.request": ("review.decided",),
    "publish.request": ("publish.completed", "publish.failed"),
    "archive.write": ("archive.written",),
}
PEOPLE = {"review.request", "guardrail.review.request"}
# app.failures.step, as the orchestrator writes it -> the commands it can belong to
FAILURE_STEPS = {"context": ("context.run", "context.revise"), "agents": ("agent.run",),
                 "consolidation": ("consolidation.run", "consolidation.resume"), "finalize": ("consolidation.finalize",),
                 "publish": ("publish.request",), "review_post": ("review.request",),
                 "context_update": ("context.update",), "archive": ("archive.write",)}
# the span-name prefix of a layer box -> the commands whose step it runs in
BOXES = {"context.": ("context.run", "context.revise", "context.update"),
         "consolidation.": ("consolidation.run", "consolidation.resume", "consolidation.finalize")}
SUMS = ("llm_calls", "tool_calls", "repairs", "tokens_in", "tokens_out", "cost_usd", "list_cost_usd")


def _same(step: dict, run_id, task_id) -> bool:
    return step["task_id"] == task_id and (run_id is None or step["run_id"] is None or step["run_id"] == run_id)


def _latest(steps, commands, run_id, task_id, *, before=None, open_only=False) -> dict | None:
    found = [s for s in steps if s["step"] in commands and _same(s, run_id, task_id)
             and not (open_only and s["ended_at"]) and not (before and s["started_at"] > before)]
    return found[-1] if found else None


def _status(type_: str, body: dict) -> str:
    if type_ == "agent.completed":
        return body["status"]
    if type_.endswith(".decided"):
        return body.get("decision") or "decided"
    return "failed" if type_.endswith(".failed") else "held" if type_ == "consolidation.held" else "ok"


def _usage(type_: str, body: dict) -> tuple[int, int]:
    """(model calls, tool calls) a reply reports. Consolidation reports the policy agent's tool calls in its own part."""
    u = body.get("usage") or {}
    tools = u.get("tool_calls") or {}
    if type_ == "consolidation.completed" and not tools:
        tools = {f"{part}.{t}": n for part, v in u.items() if isinstance(v, dict) for t, n in (v.get("tool_calls") or {}).items()}
    return u.get("llm_calls") or 0, sum(tools.values())


def steps(events: list[dict]) -> list[dict]:
    """Each command and the reply that ends it, in event-log order. A command with attempt > 1 is a retry of the same step."""
    out: list[dict] = []
    for e in events:
        b, at, type_ = e["envelope"]["body"], e["at"], e["type"]
        if type_ in ENDS:
            again = (b.get("attempt") or 1) > 1 and _latest(out, (type_,), b.get("run_id"), b.get("task_id"))
            if again:
                again.update(attempts=again["attempts"] + 1, ended_at=None, status="open", deadline=b.get("deadline"))
                continue
            out.append({"step": type_, "run_id": b.get("run_id"), "task_id": b.get("task_id"), "agent": b.get("agent"),
                        "kind": "people" if type_ in PEOPLE else "work", "started_at": at, "ended_at": None,
                        "status": "open", "attempts": 1, "deadline": b.get("deadline"), "failures": [],
                        "llm_calls": 0, "tool_calls": 0, "repairs": 0, "tokens_in": None, "tokens_out": None,
                        "models": [], "cost_usd": None, "list_cost_usd": None})
            continue
        commands = [c for c, ends in ENDS.items() if type_ in ends]
        if commands and (s := _latest(out, commands, b.get("run_id"), b.get("task_id"), open_only=True)):
            calls, tools = _usage(type_, b)
            s.update(ended_at=at, status=_status(type_, b), llm_calls=s["llm_calls"] + calls, tool_calls=s["tool_calls"] + tools)
    for s in out:
        done = s["ended_at"] is not None
        s["duration_s"] = (s["ended_at"] - s["started_at"]).total_seconds() if done else None
        s["retries"] = s["attempts"] - 1
        s["working_s"] = (0 if s["kind"] == "people" else s["duration_s"]) if done else None
        s["waiting_s"] = (s["duration_s"] if s["kind"] == "people" else 0) if done else None
    return out


def _add(a, b):
    return None if a is None or b is None else a + b


def _ns_time(ns: int) -> datetime:
    return datetime.fromtimestamp(ns / 1e9, UTC)


def _owner(span: dict, by_id: dict, all_steps: list[dict]) -> dict | None:
    """The step a span ran in: its nearest ancestor with a task_id (an agent task), or a layer box of its run."""
    run_id, p, commands, task_id = None, span, None, None
    while p is not None and commands is None:
        a = p["attributes"]
        run_id = run_id or a.get("run_id")
        if a.get("task_id"):
            commands, task_id = ("agent.run",), a["task_id"]
        else:
            commands = next((c for prefix, c in BOXES.items() if p["name"].startswith(prefix)), None)
        p = by_id.get(p.get("parent_id"))
    if commands is None:
        return None
    start = _ns_time(span["start_ns"])
    return (_latest(all_steps, commands, run_id, task_id, before=start)
            or _latest(all_steps, commands, run_id, task_id))


def _add_spans(all_steps: list[dict], spans: list[dict], prices: dict) -> None:
    for s in all_steps:
        s.update(tokens_in=0, tokens_out=0, cost_usd=0.0, list_cost_usd=0.0)
    by_id = {s["span_id"]: s for s in spans}
    for span in spans:
        gateway, repair = span["name"] == "service.model_gateway", span["name"].endswith(".repair")
        if not (gateway or repair) or (step := _owner(span, by_id, all_steps)) is None:
            continue
        if repair:
            step["repairs"] += 1
            continue
        a = span["attributes"]
        tin, tout, model = a.get("tokens_in") or 0, a.get("tokens_out") or 0, a.get("model")
        actual, listed = cost(prices, model, tin, tout)
        step.update(tokens_in=step["tokens_in"] + tin, tokens_out=step["tokens_out"] + tout,
                    cost_usd=_add(step["cost_usd"], actual), list_cost_usd=_add(step["list_cost_usd"], listed))
        if model and model not in step["models"]:
            step["models"].append(model)


def _context_calls(pool, case_id: str, all_steps: list[dict]) -> None:
    """The Brain's calls per context box, from the `calls` count in its step record's checks; a second call is a repair."""
    with pool.connection() as conn:
        rows = conn.execute("""SELECT run_id, (checks->>'calls')::int FROM app.step_io
                               WHERE case_id = %s AND component LIKE 'context.%%' AND checks ? 'calls' AND run_id IS NOT NULL""",
                            (case_id,)).fetchall()
    for run_id, calls in rows:
        if step := next((s for s in all_steps if s["step"] in ("context.run", "context.revise") and s["run_id"] == run_id), None):
            step["llm_calls"] += calls
            step["repairs"] += max(calls - 1, 0)


def _total(items: list[dict]) -> dict:
    out = {k: 0 for k in SUMS}
    for s in items:
        for k in SUMS:
            out[k] = _add(out[k], s[k])
    return out


def case_metrics(pool, case_id: str, *, run_id: str | None = None, spans: list[dict] | None = None,
                 prices: dict | None = None) -> dict | None:
    """{case_id, trace_id, runs: [{run_id, round, state, elapsed_s, working_s, waiting_s, <sums>, failures, steps}],
    totals, unmatched_failures}. Steps with no run (publishing, archiving) form a last group with run_id None.
    Tokens and cost are None unless the case's spans are given (JaegerRead.trace). None if there is no such case."""
    case = rec.get_case(pool, case_id)
    if case is None:
        return None
    all_steps = steps(rec.events_since(pool, case_id, 0))
    with pool.connection() as conn:
        failures = conn.cursor(row_factory=dict_row).execute(
            "SELECT run_id, task_id, step, reason_code, at FROM app.failures WHERE case_id = %s ORDER BY failure_id",
            (case_id,)).fetchall()
    unmatched = []
    for f in failures:
        s = _latest(all_steps, FAILURE_STEPS.get(f["step"], ()), f["run_id"], f["task_id"], before=f["at"])
        if s:
            s["failures"].append(f["reason_code"])
        else:
            unmatched.append({k: f[k] for k in ("run_id", "task_id", "step", "reason_code")})
    _context_calls(pool, case_id, all_steps)
    if spans is not None:
        _add_spans(all_steps, spans, prices if prices is not None else load_prices())

    runs = [{"run_id": r["run_id"], "round": r["round"], "state": r["state"]} for r in rec.runs_for_case(pool, case_id)]
    runs.append({"run_id": None, "round": None, "state": None})
    out = []
    for run in runs:
        mine = [s for s in all_steps if s["run_id"] == run["run_id"]]
        if (run_id and run["run_id"] != run_id) or (run["run_id"] is None and not mine):
            continue
        times = [t for s in mine for t in (s["started_at"], s["ended_at"]) if t]
        elapsed = (max(times) - min(times)).total_seconds() if times else 0
        waiting = sum(s["waiting_s"] or 0 for s in mine)
        out.append(run | {"elapsed_s": elapsed, "waiting_s": waiting, "working_s": elapsed - waiting, **_total(mine),
                          "failures": sum(len(s["failures"]) for s in mine), "steps": mine})
    return {"case_id": case_id, "trace_id": case["trace_id"], "runs": out,
            "totals": _total([s for r in out for s in r["steps"]]) | {"failures": sum(r["failures"] for r in out)},
            "unmatched_failures": unmatched}


def table(report: dict) -> str:
    """One line per step, one per run total: the CLI's view."""
    def num(v, fmt="{:.0f}"):
        return "-" if v is None else fmt.format(v)

    def money(v):
        return "n/a" if v is None else f"${v:.4f}"

    head = f"{'step':<26}{'task':<32}{'status':<11}{'start':<10}{'dur s':>8}{'wait s':>8}{'att':>4}{'llm':>5}" \
           f"{'tools':>6}{'rep':>4}{'tok in':>9}{'tok out':>9}{'cost':>10}{'list':>10}  failures"
    lines = [f"case {report['case_id']}  trace {report['trace_id']}"]
    for run in report["runs"]:
        lines += ["", f"run {run['run_id'] or '(case-level: no run)'}  round {run['round'] or '-'}  state {run['state'] or '-'}", head]
        for s in run["steps"]:
            lines.append(f"{s['step']:<26}{(s['task_id'] or '-'):<32}{s['status']:<11}{s['started_at']:%H:%M:%S}  "
                         f"{num(s['duration_s'], '{:.2f}'):>8}{num(s['waiting_s'], '{:.0f}'):>8}{s['attempts']:>4}"
                         f"{s['llm_calls']:>5}{s['tool_calls']:>6}{s['repairs']:>4}{num(s['tokens_in']):>9}"
                         f"{num(s['tokens_out']):>9}{money(s['cost_usd']):>10}{money(s['list_cost_usd']):>10}  "
                         f"{','.join(s['failures']) or '-'}")
        lines.append(f"{'run total':<26}{'':<32}{'':<11}{'':<10}{run['elapsed_s']:>8.1f}{run['waiting_s']:>8.0f}{'':>4}"
                     f"{run['llm_calls']:>5}{run['tool_calls']:>6}{run['repairs']:>4}{num(run['tokens_in']):>9}"
                     f"{num(run['tokens_out']):>9}{money(run['cost_usd']):>10}{money(run['list_cost_usd']):>10}  "
                     f"{run['failures']} failures; working {run['working_s']:.1f}s, waiting on people {run['waiting_s']:.0f}s")
    t = report["totals"]
    lines += ["", f"case total: {t['llm_calls']} model calls, {t['tool_calls']} tool calls, {t['repairs']} repairs, "
                  f"tokens {num(t['tokens_in'])} in / {num(t['tokens_out'])} out, cost {money(t['cost_usd'])} "
                  f"(list price {money(t['list_cost_usd'])}), {t['failures']} failures"]
    if t["tokens_in"] is None:
        lines.append("tokens and cost: n/a (no spans read; they come from the model gateway's spans in Jaeger)")
    return "\n".join(lines)
