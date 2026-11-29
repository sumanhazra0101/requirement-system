"""A small RC-2026-0142 case written straight into the shared records (no orchestrator code runs), and the spans
Jaeger would hold for it. Times are seconds after T0.

run-01 (round 1): context 0-30s; task live-0001 attempt 1 sent at 31s and missed its deadline, attempt 2 at 332s
answered at 340s; task past-0001 31-40s; consolidation 341-401s; draft publish 402-405s (no run_id); review 406s,
decided an hour later. run-02 (round 2): context.revise 4100-4110s; task live-0003 sent at 4111s, never answered."""
from datetime import UTC, datetime, timedelta

from psycopg.types.json import Jsonb

from reqagent.stores import records as rec

CASE, TRACE = "RC-2026-0142", "tr-4f1c2a9e"
R1, R2 = "run-RC-2026-0142-01", "run-RC-2026-0142-02"
LIVE1, PAST1, LIVE3 = "task-RC-2026-0142-live-0001", "task-RC-2026-0142-past-0001", "task-RC-2026-0142-live-0003"
T0 = datetime(2026, 11, 29, 10, 0, tzinfo=UTC)


def t(s: float) -> datetime:
    return T0 + timedelta(seconds=s)


# (seconds, type, body). Commands carry attempt and deadline, as the orchestrator's do.
EVENTS = [
    (0, "context.run", {"command": "context.run", "run_id": R1, "attempt": 1, "deadline": t(900)}),
    (30, "context.completed", {"event": "context.completed", "run_id": R1}),
    (31, "agent.run", {"command": "agent.run", "run_id": R1, "task_id": LIVE1, "agent": "live_system_verifier",
                       "attempt": 1, "deadline": t(331)}),
    (31, "agent.run", {"command": "agent.run", "run_id": R1, "task_id": PAST1, "agent": "precedent", "attempt": 1,
                       "deadline": t(331)}),
    (40, "agent.completed", {"event": "agent.completed", "run_id": R1, "task_id": PAST1, "agent": "precedent",
                             "status": "not_found", "usage": {"llm_calls": 1, "loops": 0,
                                                              "tool_calls": {"past_data.search": 1}}}),
    (332, "agent.run", {"command": "agent.run", "run_id": R1, "task_id": LIVE1, "agent": "live_system_verifier",
                        "attempt": 2, "deadline": t(632)}),
    (340, "agent.completed", {"event": "agent.completed", "run_id": R1, "task_id": LIVE1, "agent": "live_system_verifier",
                              "status": "answered", "usage": {"llm_calls": 2, "loops": 0,
                                                              "tool_calls": {"live_system.read": 2, "case.search": 1}}}),
    (341, "consolidation.run", {"command": "consolidation.run", "run_id": R1, "round": 1, "attempt": 1, "deadline": t(2141)}),
    (401, "consolidation.completed", {"event": "consolidation.completed", "run_id": R1,
                                      "usage": {"llm_calls": 4, "consolidation": {"llm_calls": 3},
                                                "policy_agent": {"llm_calls": 1, "tool_calls": {"policy.search": 2}},
                                                "guardrails_calls": 1}}),
    (402, "publish.request", {"command": "publish.request", "round": 1, "attempt": 1, "mode": "draft", "deadline": t(462)}),
    (405, "publish.completed", {"event": "publish.completed", "round": 1, "mode": "draft", "failed": []}),
    (406, "review.request", {"command": "review.request", "run_id": R1, "round": 1, "attempt": 1,
                             "deadline": t(406 + 3 * 86400)}),
    (4006, "review.decided", {"event": "review.decided", "run_id": R1, "round": 1, "decision": "rejected"}),
    (4100, "context.revise", {"command": "context.revise", "run_id": R2, "attempt": 1, "deadline": t(5000)}),
    (4110, "context.completed", {"event": "context.completed", "run_id": R2}),
    (4111, "agent.run", {"command": "agent.run", "run_id": R2, "task_id": LIVE3, "agent": "live_system_verifier",
                         "attempt": 1, "deadline": t(4411)}),
]


def seed(pool) -> None:
    rec.create_case(pool, CASE, TRACE)
    with pool.connection() as conn:
        for run_id, round_, state in ((R1, 1, "tasks_closed"), (R2, 2, "agents_running")):
            conn.execute("INSERT INTO app.runs (run_id, case_id, round, started_by, state) VALUES (%s,%s,%s,%s,%s)",
                         (run_id, CASE, round_, "package.ingested" if round_ == 1 else "revision.plan", state))
        for task_id, run_id, agent, state in ((LIVE1, R1, "live_system_verifier", "answered"),
                                              (PAST1, R1, "precedent", "not_found"),
                                              (LIVE3, R2, "live_system_verifier", "sent"),
                                              ("task-RC-2026-0142-live-0004", R2, "live_system_verifier", "waiting")):
            conn.execute("INSERT INTO app.tasks (task_id, run_id, case_id, agent, state) VALUES (%s,%s,%s,%s,%s)",
                         (task_id, run_id, CASE, agent, state))
        for n, (s, type_, body) in enumerate(EVENTS):
            body = {k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in body.items()} | {"case_id": CASE}
            env = {"message_id": f"msg-{n:08x}", "trace_id": TRACE, "case_id": CASE, "body": body}
            conn.execute("INSERT INTO app.events (message_id, idem_key, case_id, type, envelope, at) VALUES (%s,%s,%s,%s,%s,%s)",
                         (env["message_id"], f"k{n}", CASE, type_, Jsonb(env), t(s)))
        conn.execute("""INSERT INTO app.failures (case_id, run_id, task_id, step, reason_code, detail, failure_key, at)
                        VALUES (%s,%s,%s,'agents','deadline_missed','no answer by the deadline','f1',%s)""",
                     (CASE, R1, LIVE1, t(331)))
        steps = [  # (component, run_id, output, checks)
            ("ingestion.package_store", None,
             {"manifest": {"counts": {"accepted": 3, "quarantined": 1, "rejected": 0, "incomplete_coverage": 0}}}, None),
            ("context.extract_items", R1, [{"item_id": "i1"}, {"item_id": "i2"}, {"item_id": "i3"}],
             {"dropped": [{"item_id": "i4", "check": "part_ids"}], "changed": [], "calls": 2}),
            ("context.organise_topics", R1, {}, {"fixed": [], "noise_item_ids": [], "calls": 1}),
        ]
        for component, run_id, output, checks in steps:
            conn.execute("""INSERT INTO app.step_io (case_id, run_id, component, input, output, checks, status, ended_at)
                            VALUES (%s,%s,%s,'{}',%s,%s,'ok',now())""",
                         (CASE, run_id, component, Jsonb(output), Jsonb(checks) if checks is not None else None))


def _ns(s: float) -> int:
    return int(t(s).timestamp() * 1e9)


# As JaegerRead.trace returns them. Model gateway spans carry the tokens; the step they belong to is found through
# their parents (a task_id, or a context./consolidation. box of the run).
SPANS = [
    {"span_id": "a1", "parent_id": None, "name": "agent.live_system_verifier.step.S1", "start_ns": _ns(333),
     "attributes": {"case_id": CASE, "task_id": LIVE1}},
    {"span_id": "a2", "parent_id": "a1", "name": "model_step.model_call", "start_ns": _ns(333),
     "attributes": {"task_id": LIVE1, "model": "model_gateway", "tokens_in": 0, "tokens_out": 0}},
    {"span_id": "a3", "parent_id": "a2", "name": "service.model_gateway", "start_ns": _ns(333),
     "attributes": {"run_id": R1, "model": "m-free", "tokens_in": 2000, "tokens_out": 500}},
    {"span_id": "a4", "parent_id": "a1", "name": "model_step.repair", "start_ns": _ns(334), "attributes": {"task_id": LIVE1}},
    {"span_id": "c1", "parent_id": None, "name": "consolidation.requirement_drafter", "start_ns": _ns(350),
     "attributes": {"run_id": R1}},
    {"span_id": "c2", "parent_id": "c1", "name": "service.model_gateway", "start_ns": _ns(350),
     "attributes": {"run_id": R1, "model": "m-paid", "tokens_in": 10000, "tokens_out": 4000}},
    {"span_id": "x1", "parent_id": None, "name": "context.extract_items", "start_ns": _ns(10), "attributes": {"run_id": R1}},
    {"span_id": "x2", "parent_id": "x1", "name": "service.model_gateway", "start_ns": _ns(10),
     "attributes": {"run_id": R1, "model": "m-paid", "tokens_in": 1000, "tokens_out": 1000}},
]

# USD per million tokens. m-free is on a free tier: it costs nothing, but its list price is still shown.
PRICES = {"m-paid": {"input": 1.0, "output": 2.0, "tier": "paid"},
          "m-free": {"input": 0.30, "output": 2.50, "tier": "free"}}
