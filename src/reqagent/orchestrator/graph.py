"""The orchestrator as a LangGraph graph whose nodes and edges are all code (architecture-overview.md §3, §4).
No node lets a model choose what runs next.

Crash safety. LangGraph checkpoints the state after every node, and re-runs a node from its start if the process
stopped inside it. So every side effect of a node is safe to repeat:
- every command and reply is written to the event log under a full-length key built from the case, the step and the
  attempt; a node that runs again finds the reply in the log and does not call the layer again, and a command that was
  logged but not answered is sent again with the values that were logged;
- a post (review request) has no reply: it is sent, then logged, so a crash between the two re-sends it rather than
  losing it (the receiver ignores a repeat of the same review_id);
- every state change goes forward along the node's own path and skips the states already reached;
- failure records and attempts are written with keys, once.

Boundary checks. Every reply is checked against the command it answers (type, IDs, status, keys). A reply that does
not fit is a failure with `invalid_reply`, never a hang.

Deadlines and retries (§4.4, §4.5). Every command has a deadline. No answer by then counts as failed with
`deadline_missed`. A failed attempt is retried up to the limit in configuration; then the failure is final.

No content. The graph state, the orchestrator's tables and its event log hold IDs, statuses and keys. agent_task
bodies stay with the context layer and review decisions with the review service; both are fetched only to be
forwarded, and content fields are removed from what is logged."""
import hashlib
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextvars import copy_context
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Callable

from langgraph.errors import GraphBubbleUp
from pydantic import BaseModel, ValidationError
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from reqagent.config.loader import Configuration
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import CaseState, ReasonCode, RunState, SpanStatus, TaskState, is_closed
from reqagent.core.envelope import Envelope
from reqagent.core.schema_registry import REGISTRY
from reqagent.observability import tracing
from reqagent.orchestrator.state import CaseState as State
from reqagent.orchestrator import revision
from reqagent.orchestrator.state import check_update
from reqagent.orchestrator.usage import case_usage
from reqagent.stores import records as rec

PRODUCER = "orchestrator@0.1.0"
SCHEMA_OF = {r.model: name for name, r in REGISTRY.items()}
ARCHIVE_INCLUDE = ["all_rounds_outputs", "reviews", "revision_plans", "dispatches", "task_results", "snapshots",
                   "run_records", "case_record"]  # architecture-overview.md §4.9
CONTENT_FIELDS = {"agent_tasks", "agent_task", "evidence", "more_evidence", "llm_content", "inputs", "policies", "comment",
                  "close_reason", "detail"}
REPLY_STATES = {TaskState.answered, TaskState.not_found, TaskState.needs_human, TaskState.failed}
MESSAGE_TYPES = set(m.MESSAGE_MODELS.values())


def _now() -> datetime:
    return datetime.now(timezone.utc)


def default_grants(case_id: str, task_id: str, agent: str) -> str:
    """Stand-in until the identity service is stitched in: a grant ID per task."""
    return "grt-" + hashlib.sha256(f"{case_id}|{task_id}|{agent}".encode()).hexdigest()[:6]


@dataclass
class Deps:
    layers: object  # one attribute per port: context, agents, consolidation, publisher, review_channel, guardrail_owner, archive
    pool: object
    config: Configuration
    grants: Callable[[str, str, str], str] = default_grants
    clock: Callable[[], datetime] = field(default=_now)


class DeadlineMissed(Exception):
    pass


class InvalidReply(Exception):
    """A layer answered with something that is not a message."""


class LayerError(Exception):
    """A layer raised an ordinary error instead of answering: a failure with internal_error, retried like any other.
    A process crash (BaseException) is not caught anywhere: the process stops and resumes from its checkpoint."""


@dataclass(frozen=True)
class Failure:
    reason: ReasonCode
    detail: str
    checkpoint: dict | None = None



# --- the event log ------------------------------------------------------------------
def _key(*parts) -> str:
    return hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()


def _redact(value):
    """Remove content before logging: each content field keeps its type but is emptied."""
    if isinstance(value, dict):
        return {k: (type(v)() if k in CONTENT_FIELDS and isinstance(v, (dict, list, str)) else _redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


def _log(d: Deps, s: dict, key: str, msg) -> int | None:
    """Write a message to the event log, without its content. Returns None if a message with this key is already there."""
    body = _redact(msg.model_dump(mode="json", by_alias=True))
    if isinstance(msg, m.AgentRun):  # its IDs only, so a reply logged before a crash can be checked again
        body["agent_task"] = {"task_id": msg.agent_task.task_id, "reply_schema": msg.agent_task.reply_schema}
    if isinstance(msg, (m.GuardrailReviewDecided, m.ConsolidationResume)):
        for x in body.get("decisions", []):
            x["reason"] = None  # the owner's reason, like their comment, stays with the decision
    if isinstance(msg, m.ConsolidationFinalize):
        body["reason"] = ""  # a person's free text: forwarded to consolidation, never kept here
    if isinstance(msg, (m.ConsolidationCompleted, m.ReviewRequest)):
        for flag in body.get("policy_flags", []):
            flag["reason"] = None  # the verdict text stays with consolidation
    env = Envelope(schema=SCHEMA_OF[type(msg)], message_id=f"msg-{_key(key)[:8]}", trace_id=s["trace_id"],
                   case_id=s["case_id"], package_id=(s.get("package_ids") or [None])[-1], produced_by=PRODUCER,
                   produced_at=d.clock(), body=body)
    return rec.append_event(d.pool, s["case_id"], env.message_id, getattr(msg, "command", None) or msg.event,
                            env.model_dump(mode="json"), idem_key=key)


def _timed(fn, cmd, deadline: datetime, clock):
    """Call a port, giving up at the deadline. A call that outlives it is abandoned on its own background thread
    (Python cannot stop it); its late answer is ignored, and it never keeps the process from exiting.
    An ordinary error from the layer becomes LayerError; a crash (BaseException) goes straight through."""
    box: dict = {}

    def run():
        try:
            box["value"] = fn(cmd)
        except BaseException as e:  # noqa: BLE001 - handed to the caller below
            box["error"] = e

    worker = threading.Thread(target=copy_context().run, args=(run,), daemon=True)
    worker.start()
    worker.join(timeout=max(0.0, (deadline - clock()).total_seconds()))
    if worker.is_alive():
        raise DeadlineMissed(f"no answer by {deadline.isoformat()}")
    if "error" in box:
        if isinstance(box["error"], Exception):  # its text may carry content: only the error's type is kept
            raise LayerError(f"{type(box['error']).__name__} raised by the layer")
        raise box["error"]
    return box["value"]


def _call(d: Deps, s: dict, step: tuple, cmd, port_fn, *, post: bool = False, before_send=None, give_up_at=None):
    """Send a command through a port once (see the module docstring). `give_up_at` overrides the command's deadline
    as the time to stop waiting (a review request's deadline is the reviewer's; the post itself is one call)."""
    key = _key(s["case_id"], *step)
    if post:
        if rec.get_event(d.pool, key):
            return None
        _timed(port_fn, cmd, give_up_at or cmd.deadline, d.clock)
        _log(d, s, key, cmd)
        return None
    if logged := rec.get_event(d.pool, key + ":reply"):
        return m.MESSAGE_MODELS[logged["type"]].model_validate(logged["envelope"]["body"])
    if sent := rec.get_event(d.pool, key):  # sent before a crash: it keeps the deadline it was sent with
        cmd = cmd.model_copy(update={"deadline": datetime.fromisoformat(sent["envelope"]["body"]["deadline"])})
        if d.clock() >= cmd.deadline:
            raise DeadlineMissed(f"no answer by {cmd.deadline.isoformat()} (sent before the process stopped)")
    else:
        if before_send:
            before_send()
        _log(d, s, key, cmd)
    reply = _timed(port_fn, cmd, cmd.deadline, d.clock)
    if type(reply) not in MESSAGE_TYPES:
        raise InvalidReply(f"the reply is a {type(reply).__name__}, not a message")
    _log(d, s, key + ":reply", reply)
    return reply


def _view(value):
    """A logged message, read as attributes. Its content was never logged; its IDs and statuses were."""
    if isinstance(value, dict):
        return SimpleNamespace(**{k: _view(v) for k, v in value.items()})
    if isinstance(value, list):
        return [_view(v) for v in value]
    return value


def _replayed(d: Deps, s: dict, step: tuple):
    """An attempt answered before the process stopped: (its logged command, its logged reply), else None.
    It is checked again from the log, without fetching or building anything (a layer may be down on recovery)."""
    key = _key(s["case_id"], *step)
    reply = rec.get_event(d.pool, key + ":reply")
    if not reply:
        return None
    return (_view(rec.get_event(d.pool, key)["envelope"]["body"]),
            m.MESSAGE_MODELS[reply["type"]].model_validate(reply["envelope"]["body"]))


def _reported(cmd, reply, *names) -> "Failure":
    """A layer's own failure reply. It is checked against its command like any reply, and its free text is not kept."""
    if p := _ids_problem(cmd, reply, *names):
        return Failure(ReasonCode.invalid_reply, p)
    checkpoint = getattr(reply, "checkpoint", None)
    return Failure(reply.reason, f"{reply.event} reported {reply.reason}", checkpoint and checkpoint.model_dump())


def _logged_command(d: Deps, s: dict, step: tuple) -> dict | None:
    event = rec.get_event(d.pool, _key(s["case_id"], *step))
    return event["envelope"]["body"] if event else None


def _resume_attempt(d: Deps, s: dict, step: tuple, failure_key: str, max_attempts: int) -> tuple[int | None, dict | None]:
    """Where to carry on after a crash: (attempt, None), or (None, the final failure) when every attempt has failed.
    The latest attempt sent is carried on with, unless it already has a failure recorded: then the next one is."""
    for n in range(max_attempts, 0, -1):
        failed = rec.get_failure(d.pool, f"{failure_key}:{n}")
        if failed:
            return (n + 1, None) if n < max_attempts else (None, failed)
        if rec.get_event(d.pool, _key(s["case_id"], *step, n)):
            return n, None
    return 1, None


def _advance(d: Deps, case_id: str, path: list[CaseState], upto: CaseState) -> None:
    """Move the case forward along this node's path, up to `upto`, skipping the states it has already reached."""
    current = CaseState(rec.get_case(d.pool, case_id)["state"])
    start = path.index(current) + 1 if current in path else 0
    for state in path[start: path.index(upto) + 1]:
        rec.set_case_state(d.pool, case_id, state)


def dependency_problem(tasks: dict[str, list[str]]) -> str | None:
    """Checked again at the boundary (§4.4): every depends_on names a known task, and there is no loop."""
    for task_id, deps in tasks.items():
        missing = [dep for dep in deps if dep not in tasks]
        if missing:
            return f"{task_id}: depends_on names a missing task {missing[0]}"
    visiting, done = set(), set()

    def visit(task_id):
        if task_id in done:
            return None
        if task_id in visiting:
            return f"depends_on forms a loop through {task_id}"
        visiting.add(task_id)
        for dep in tasks[task_id]:
            if problem := visit(dep):
                return problem
        visiting.discard(task_id)
        done.add(task_id)
        return None

    return next((p for t in tasks if (p := visit(t))), None)


def agent_reply_problem(cmd: m.AgentRun, reply) -> str | None:
    """Does this reply answer this command? (§4.3 task states; §4.2 step 5)"""
    if not isinstance(reply, m.AgentCompleted):
        return f"expected agent.completed, got {type(reply).__name__}"
    for name in ("case_id", "run_id", "task_id", "agent"):
        if getattr(reply, name) != getattr(cmd, name):
            return f"{name} {getattr(reply, name)!r} does not match the command's {getattr(cmd, name)!r}"
    if reply.status not in REPLY_STATES:
        return f"status {reply.status} is not a reply status"
    if reply.status != TaskState.failed and not reply.result_key:
        return f"status {reply.status} without a result_key"
    if reply.status != TaskState.failed and reply.reply_schema != cmd.agent_task.reply_schema:
        return f"reply_schema {reply.reply_schema!r} is not the task's {cmd.agent_task.reply_schema!r}"
    return None


def outputs_problem(outputs) -> str | None:
    """consolidation.completed must carry the BRD and the ERD, each with its Markdown and PDF (§4.2 step 7)."""
    kinds = sorted(o.kind for o in outputs)
    if kinds != ["brd", "erd"]:
        return f"outputs {kinds}, expected brd and erd"
    missing = [o.kind for o in outputs if not o.renditions or set(o.renditions) != {"md", "pdf"}]
    if missing:
        return f"{', '.join(missing)} without both renditions"
    unhashed = [o.kind for o in outputs if not o.content_sha256]
    return f"{', '.join(unhashed)} without a content hash (§4.11)" if unhashed else None


def _ids_problem(cmd, reply, *names) -> str | None:
    for name in names:
        if getattr(reply, name, None) != getattr(cmd, name, None):
            return f"{name} {getattr(reply, name, None)!r} does not match the command's {getattr(cmd, name, None)!r}"
    return None


def _node(name: str, pool):
    """Each node runs inside a span named after it, and may not put content into the state."""
    def wrap(fn):
        def run(s):
            case = s.get("case_id") and rec.get_case(pool, s["case_id"])
            if case and case["state"] == CaseState.failed and s.get("status") != "resuming":
                # Replayed after the step had already failed the case: nothing more happens until a person resumes it.
                return {"status": "failed"}
            with tracing.span(f"orchestrator.{name}", trace_id=s.get("trace_id"), case_id=s.get("case_id"),
                              run_id=s.get("run_id"), round=s.get("round"), not_failures=(GraphBubbleUp,)):
                update = fn(s) or {}
            if s.get("status") == "resuming" and "status" not in update:
                update["status"] = "running"  # the first step after a person's resume ran
            if update.get("status") == "failed":
                update["failed_in"] = name  # where a person's resume starts again
            check_update(update)
            return update
        run.__name__ = name
        return run
    return wrap


def build_graph(d: Deps) -> StateGraph:
    def node(name):
        return _node(name, d.pool)

    def minutes(n):
        return d.clock() + timedelta(minutes=n)

    def call_deadline():  # a single call to a service: its timeout, once per try
        t = d.config.limits.tool
        return d.clock() + timedelta(seconds=t.timeout_seconds * (t.retries + 1))

    def with_retries(s, step: tuple, build, port_fn, check, *, failure_key, run_id=None, task_id=None, step_name="") -> tuple:
        """Send a command, retrying a failed attempt up to the limit. Returns (reply, None) or (None, final Failure).
        After a person resumes a failed case, the attempts start afresh (the keys carry the resume count)."""
        if n := s.get("resumes", 0):
            step, failure_key = step + ("resume", n), f"{failure_key}:resume{n}"
        first, final = _resume_attempt(d, s, step, failure_key, d.config.limits.task.attempts)
        if final:  # every attempt failed before the process stopped
            return None, Failure(final["reason_code"], final["detail"] or "")
        failure = None
        for attempt in range(first, d.config.limits.task.attempts + 1):
            with tracing.span(f"orchestrator.{step_name}_attempt", case_id=s["case_id"], run_id=run_id, attempt=attempt) as span:
                try:
                    if done := _replayed(d, s, step + (attempt,)):
                        cmd, reply = done
                    else:
                        cmd = build(attempt)  # may fetch from a layer: its errors count against this attempt
                        reply = _call(d, s, step + (attempt,), cmd, port_fn)
                    failure = check(cmd, reply)
                except DeadlineMissed as e:
                    failure = Failure(ReasonCode.deadline_missed, str(e))
                except LayerError as e:
                    failure = Failure(ReasonCode.internal_error, str(e))
                except InvalidReply as e:
                    failure = Failure(ReasonCode.invalid_reply, str(e))
                if failure is None:
                    return reply, None
                span.fail(failure.reason)
            rec.record_failure(d.pool, s["case_id"], run_id, task_id, step=step_name, reason=failure.reason,
                               detail=failure.detail, checkpoint=failure.checkpoint, key=f"{failure_key}:{attempt}")
        return None, failure

    # --- step 1: package.ingested opens a run --------------------------------------
    def dispatch_check(cmd, reply):
        if isinstance(reply, m.ContextFailed):
            return _reported(cmd, reply, "case_id", "run_id")
        if not isinstance(reply, m.ContextCompleted):
            return Failure(ReasonCode.invalid_reply, f"expected context.completed, got {type(reply).__name__}")
        if p := _ids_problem(cmd, reply, "case_id", "run_id"):
            return Failure(ReasonCode.invalid_reply, p)
        listed = [t.task_id for t in reply.dispatch.tasks]
        if len(set(listed)) != len(listed):
            return Failure(ReasonCode.invalid_reply, "the dispatch names a task more than once")
        prefix = f"task-{cmd.case_id}-"
        for t in reply.dispatch.tasks:  # a task may only belong to this case (it is never moved from another)
            row = rec.get_task(d.pool, t.task_id)
            if not t.task_id.startswith(prefix) or (row and row["case_id"] != cmd.case_id):
                return Failure(ReasonCode.invalid_reply, f"task {t.task_id} does not belong to {cmd.case_id}")
        return None


    def add_dispatch(s, run_id: str, reply: m.ContextCompleted, tasks: dict) -> dict:
        """Check a dispatch's dependencies and agents (§4.4), then record its tasks under the run."""
        known = {k: v["depends_on"] for k, v in tasks.items()} | {t.task_id: t.depends_on for t in reply.dispatch.tasks}
        unknown = sorted({t.agent for t in reply.dispatch.tasks if t.agent not in d.config.limits.task.deadline_minutes})
        if problem := (f"unknown agent {unknown[0]}" if unknown else dependency_problem(known)):
            with tracing.span("orchestrator.dispatch_check", case_id=s["case_id"], run_id=run_id) as span:
                span.fail(ReasonCode.invalid_reply)
            rec.record_failure(d.pool, s["case_id"], run_id, None, step="context", reason=ReasonCode.invalid_reply,
                               detail=problem, checkpoint=None, key=f"{run_id}:dispatch")
            rec.set_run_state(d.pool, run_id, RunState.failed)
            return {"status": "failed"}
        for t in reply.dispatch.tasks:
            rec.upsert_task(d.pool, t.task_id, run_id, s["case_id"], agent=t.agent, depends_on=t.depends_on, state=t.status)
            tasks[t.task_id] = {"agent": t.agent, "run_id": run_id, "depends_on": t.depends_on, "state": str(t.status),
                                "attempts": 0, "result_key": None, "reason": None, "settled": None}
        return {"tasks": tasks, "open_question_ids": s["open_question_ids"] + reply.dispatch.open_question_ids,
                "dispatch_ids": s["dispatch_ids"] + [reply.dispatch.dispatch_id]}

    def _open_run(s, env: dict, round_: int) -> dict:
        """A package's own run (§4.6), recorded once: a replay finds the run it already opened."""
        ev = m.PackageIngested.model_validate(env["body"])
        mine = [r for r in rec.runs_for_case(d.pool, ev.case_id) if r["package_id"] == ev.package_id]
        run_id = mine[0]["run_id"] if mine else ids.run_id(ev.case_id, len(rec.runs_for_case(d.pool, ev.case_id)) + 1)
        rec.add_run(d.pool, run_id, ev.case_id, round_=round_, started_by="package.ingested", package_id=ev.package_id)
        rec.append_event(d.pool, ev.case_id, env["message_id"], "package.ingested", env,
                         idem_key=f"in:{ev.case_id}:{env['message_id']}")
        return {"run_id": run_id, "round": round_, "envelope": env, "incoming": None, "revision": {},
                "package_ids": s.get("package_ids", []) + [ev.package_id]}

    @node("intake")
    def intake(s):
        env = s["envelope"]
        ev = m.PackageIngested.model_validate(env["body"])
        rec.create_case(d.pool, ev.case_id, s["trace_id"])
        round_ = s.get("round", 1)
        case = rec.get_case(d.pool, ev.case_id)
        if case["state"] in (CaseState.done, CaseState.closed) and ev.package_id not in s.get("package_ids", []):
            round_ += 1  # a package after the case finished: a new round, and a new version (§4.6)
            rec.set_case_state(d.pool, ev.case_id, CaseState.collecting)
        opened = _open_run(s, env, round_)
        return opened | {
                "tasks": s.get("tasks", {}), "cycle": s.get("cycle", 0), "status": "running",
                "open_question_ids": s.get("open_question_ids", []), "dispatch_ids": s.get("dispatch_ids", []),
                "policy_flags": [], "feedback_keys": s.get("feedback_keys", [])}

    # --- §4.6: a package arriving during the review supersedes it -------------------------------------
    @node("new_package")
    def new_package(s):
        _advance(d, s["case_id"], [CaseState.collecting], CaseState.collecting)
        return _open_run(s, s["incoming"], s["round"] + 1)

    # --- steps 2-3: the context layer builds the tasks --------------------------------
    @node("context_run")
    def context_run(s):
        def build(attempt):
            return m.ContextRun(command="context.run", run_id=s["run_id"], case_id=s["case_id"], attempt=attempt,
                                event=m.PackageIngested.model_validate(s["envelope"]["body"]),
                                deadline=minutes(d.config.limits.thresholds.context_run_deadline_minutes))

        check = dispatch_check

        if rec.get_run(d.pool, s["run_id"])["state"] == RunState.failed:  # a person resumed the failed run
            rec.set_run_state(d.pool, s["run_id"], RunState.context_running)
        reply, failure = with_retries(s, (s["run_id"], "context.run"), build, d.layers.context.run, check,
                                      failure_key=f"{s['run_id']}:context", run_id=s["run_id"], step_name="context")
        if failure:
            rec.set_run_state(d.pool, s["run_id"], RunState.failed)
            return {"status": "failed"}
        update = add_dispatch(s, s["run_id"], reply, dict(s["tasks"]))
        if update.get("status") != "failed":
            rec.set_run_state(d.pool, s["run_id"], RunState.agents_running if reply.dispatch.tasks else RunState.tasks_closed)
        return update

    # --- steps 4-5: every task runs as soon as its dependencies are settled ----------------
    def _agent_run(s, task_id: str, t: dict, attempt: int, released_by: str | None) -> m.AgentRun:
        agent, lim = t["agent"], d.config.limits
        if logged := _logged_command(d, s, (task_id, "agent.run", attempt)):  # sent before a crash: same values again
            released_by = logged["released_by"]
        resume_from = None  # §4.5: a retry or a resume starts from the checkpoint, not from the beginning
        if attempt > 1:
            resume_from = (rec.get_failure(d.pool, f"{task_id}:{attempt - 1}") or {}).get("checkpoint_key")
        elif t.get("rerun_of") and not t.get("feedback_ids"):  # a failed task sent again in a later round
            old = t["rerun_of"]
            resume_from = next((f["checkpoint_key"] for n in range(lim.task.attempts, 0, -1)
                                if (f := rec.get_failure(d.pool, f"{old}:{n}")) and f.get("checkpoint_key")), None)
        tools = sorted({tool for e in d.config.needs.directory if e.handled_by == agent for tool in e.tools})
        one_call = d.clock() + timedelta(seconds=lim.tool.timeout_seconds)  # one call to the context layer
        source = t.get("rerun_of") or task_id  # a re-run (§4.8 step 13) runs the earlier task's body again
        body = _timed(lambda _: d.layers.context.agent_task(s["case_id"], source), None, one_call, d.clock)
        body = m.AgentTask.model_validate(body.model_dump(mode="json", by_alias=True) if isinstance(body, BaseModel) else body)
        if (body.task_id, body.agent) != (source, agent):
            raise InvalidReply(f"the context layer returned the body of {body.task_id} for {body.agent}, "
                               f"not of {source} for {agent}")
        if source != task_id:
            body = body.model_copy(update={"task_id": task_id})
        return m.AgentRun(command="agent.run", run_id=t["run_id"], case_id=s["case_id"], task_id=task_id, agent=agent,
                          attempt=attempt, released_by=released_by, deadline=minutes(lim.task.deadline_minutes[agent]),
                          rerun_of=t.get("rerun_of"), feedback_ids=t.get("feedback_ids", []), feedback_key=t.get("feedback_key"),
                          resume_from=resume_from,
                          limits=_limits_left(s, agent, tools),
                          access_grant=_timed(lambda _: d.grants(s["case_id"], task_id, agent), None, one_call, d.clock),
                          agent_task=body)

    def _limits_left(s, agent: str, tools: list[str]) -> m.Limits:
        """§4.7: the smaller of the agent's own limit and what is left of the case's budget (at least one, as it was sent)."""
        lim, used = d.config.limits, case_usage(d.pool, s["case_id"])
        calls_left = max(1, lim.case.model_calls - used["llm_calls"])
        tools_left = max(1, lim.case.tool_calls - sum(used["tool_calls"].values()))
        return m.Limits(llm_calls=min(lim.agent.model_calls[agent], calls_left), loops=lim.agent.loops[agent],
                        tool_calls={tool: min(lim.agent.tool_calls_per_tool, tools_left) for tool in tools})

    def _check_agent_reply(cmd, reply):
        if problem := agent_reply_problem(cmd, reply):
            return Failure(ReasonCode.invalid_reply, problem)
        if reply.status == TaskState.failed:
            return Failure(reply.reason or ReasonCode.internal_error, "the agent reported a failure",
                           reply.checkpoint and reply.checkpoint.model_dump())
        return reply

    def _attempt(s, task_id: str, t: dict, attempt: int, released_by: str | None):
        """One attempt of one task, on a worker thread: fetch its body, send it, check the reply. Returns (command or
        None, reply or Failure) and never raises for a bad or late answer. Every attempt is counted and traced.
        An attempt answered before the process stopped is checked again from the log, with nothing fetched."""
        with tracing.span("orchestrator.agent_run", case_id=s["case_id"], run_id=t["run_id"], task_id=task_id,
                          agent_id=t["agent"], attempt=attempt) as span:
            cmd, result = None, None
            if done := _replayed(d, s, (task_id, "agent.run", attempt)):
                cmd, reply = done
                result = _check_agent_reply(cmd, reply)
            else:
                try:
                    cmd = _agent_run(s, task_id, t, attempt, released_by)
                except (DeadlineMissed, LayerError) as e:
                    result = Failure(ReasonCode.internal_error, f"could not prepare the command: {e}")
                except InvalidReply as e:
                    result = Failure(ReasonCode.invalid_reply, str(e))
                except ValidationError as e:
                    result = Failure(ReasonCode.invalid_reply, f"the context layer's task body is not valid: {e.error_count()} error(s)")
            if result is None:
                try:
                    reply = _call(d, s, (task_id, "agent.run", attempt), cmd, d.layers.agents.run,
                                  before_send=lambda: rec.record_attempt(d.pool, task_id, attempt))
                    result = _check_agent_reply(cmd, reply)
                except DeadlineMissed as e:
                    result = Failure(ReasonCode.deadline_missed, str(e))
                except LayerError as e:
                    result = Failure(ReasonCode.internal_error, str(e))
                except InvalidReply as e:
                    result = Failure(ReasonCode.invalid_reply, str(e))
            elif cmd is None:
                rec.record_attempt(d.pool, task_id, attempt)  # the attempt counts even though nothing was sent
            if isinstance(result, Failure):
                span.fail(result.reason)
            elif result.status == TaskState.not_found:
                span.status(SpanStatus.not_found)
            return cmd, result

    @node("run_agents")
    def run_agents(s):
        tasks = {k: dict(v) for k, v in s["tasks"].items()}
        questions = list(s["open_question_ids"])
        order = max((t["settled"] or 0 for t in tasks.values()), default=0)
        max_attempts = d.config.limits.task.attempts
        lim = d.config.limits

        def limit_reached(task_id, why):
            """§4.7: a task over a limit is not sent; its need goes to the review as unchecked."""
            t = tasks[task_id]
            rec.record_failure(d.pool, s["case_id"], t["run_id"], task_id, step="agents", reason=ReasonCode.limit_reached,
                               detail=why, checkpoint=None, key=f"{task_id}:limit_reached")
            with tracing.span("orchestrator.agent_run", case_id=s["case_id"], run_id=t["run_id"], task_id=task_id,
                              agent_id=t["agent"]) as span:
                span.fail(ReasonCode.limit_reached)

        # Tasks per round: those over the limit are not sent (§4.7)
        round_runs = {r["run_id"] for r in rec.runs_for_case(d.pool, s["case_id"]) if r["round"] == s["round"]}
        in_round = [k for k, t in tasks.items() if t["run_id"] in round_runs]
        unsent = [k for k in in_round if tasks[k]["state"] in (TaskState.ready, TaskState.waiting)]
        allowed = max(0, lim.round.tasks - (len(in_round) - len(unsent)))
        for task_id in unsent[allowed:]:
            limit_reached(task_id, f"over the round's limit of {lim.round.tasks} tasks")
            rec.set_task_state(d.pool, task_id, TaskState.failed, reason=ReasonCode.limit_reached)
            tasks[task_id].update(state=str(TaskState.failed), reason=str(ReasonCode.limit_reached))

        def release() -> list[tuple[str, str | None]]:
            """Mark tasks whose dependency failed, and return the tasks now free to send (repeated until nothing changes)."""
            free, changed = [], True
            while changed:
                changed = False
                for task_id, t in tasks.items():
                    if t["state"] not in (TaskState.ready, TaskState.waiting):
                        continue
                    deps = [tasks[dep] for dep in t["depends_on"]]
                    if any(dep["state"] == TaskState.failed for dep in deps):
                        t.update(state=str(TaskState.failed), reason=str(ReasonCode.dependency_failed))
                        with tracing.span("orchestrator.agent_run", case_id=s["case_id"], run_id=t["run_id"], task_id=task_id,
                                          agent_id=t["agent"]) as span:
                            span.fail(ReasonCode.dependency_failed)
                        rec.record_failure(d.pool, s["case_id"], t["run_id"], task_id, step="agents",
                                           reason=ReasonCode.dependency_failed, detail="a task in depends_on failed",
                                           checkpoint=None, key=f"{task_id}:dependency_failed")
                        changed = True
                    elif all(TaskState(dep["state"]).settled for dep in deps):
                        t["state"] = str(TaskState.sent)
                        free.append((task_id, max(t["depends_on"], key=lambda dep: tasks[dep]["settled"], default=None)))
            return free

        with ThreadPoolExecutor(max_workers=max(1, len(tasks) * 2)) as pool:
            running: dict = {}  # future -> (task_id, attempt, released_by)

            def submit(task_id, attempt, released_by):
                running[pool.submit(copy_context().run, _attempt, s, task_id, tasks[task_id], attempt, released_by)] = \
                    (task_id, attempt, released_by)

            def start_task(task_id, released_by):
                attempt, final = _resume_attempt(d, s, (task_id, "agent.run"), task_id, max_attempts)
                if final:  # every attempt failed before the process stopped
                    settle(task_id, max_attempts, released_by, Failure(final["reason_code"], final["detail"] or ""), recorded=True)
                elif (why := over_budget()) and not _logged_command(d, s, (task_id, "agent.run", attempt)):
                    limit_reached(task_id, why)  # no new task starts once the case's budget is spent; running ones finish
                    settle(task_id, 0, released_by, Failure(ReasonCode.limit_reached, why), recorded=True)
                else:
                    submit(task_id, attempt, released_by)

            def over_budget() -> str | None:
                used = case_usage(d.pool, s["case_id"])
                if used["llm_calls"] >= lim.case.model_calls:
                    return f"the case has used its {lim.case.model_calls} model calls"
                if sum(used["tool_calls"].values()) >= lim.case.tool_calls:
                    return f"the case has used its {lim.case.tool_calls} tool calls"
                return None

            def settle(task_id, attempt, released_by, result, recorded=False):
                nonlocal order
                tasks[task_id]["attempts"] = attempt
                if isinstance(result, Failure) and recorded:
                    rec.set_task_state(d.pool, task_id, TaskState.failed, reason=result.reason)
                    tasks[task_id].update(state=str(TaskState.failed), reason=str(result.reason))
                elif isinstance(result, Failure):
                    rec.record_failure(d.pool, s["case_id"], tasks[task_id]["run_id"], task_id, step="agents", reason=result.reason,
                                       detail=result.detail, checkpoint=result.checkpoint, key=f"{task_id}:{attempt}")
                    if attempt < max_attempts:
                        submit(task_id, attempt + 1, released_by)  # retried; the agent resumes from its own checkpoint
                        return
                    rec.set_task_state(d.pool, task_id, TaskState.failed, reason=result.reason)
                    tasks[task_id].update(state=str(TaskState.failed), reason=str(result.reason))
                else:
                    rec.set_task_state(d.pool, task_id, result.status, result.result_key)
                    tasks[task_id].update(state=str(result.status), result_key=result.result_key, reason=None)
                    if result.status == TaskState.needs_human and task_id not in questions:
                        questions.append(task_id)  # the question itself stays in the result document (D22)
                order += 1
                tasks[task_id]["settled"] = order
                for task, released_by_ in release():
                    start_task(task, released_by_)

            for task_id, released_by in release():
                start_task(task_id, released_by)
            while running:  # every worker returns by its own deadline, so this never waits forever
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    task_id, attempt, released_by = running.pop(future)
                    settle(task_id, attempt, released_by, future.result()[1])
            for run in rec.runs_for_case(d.pool, s["case_id"]):
                if run["state"] == RunState.agents_running and all(
                        is_closed(TaskState(t["state"]), retries_left=0) for t in tasks.values() if t["run_id"] == run["run_id"]):
                    rec.set_run_state(d.pool, run["run_id"], RunState.tasks_closed)
        return {"tasks": tasks, "open_question_ids": questions}

    # --- steps 6-7: consolidation once every task is closed --------------------------------
    @node("consolidate")
    def consolidate(s):
        path = [CaseState.consolidating, CaseState.publishing_draft]
        if rec.get_case(d.pool, s["case_id"])["state"] != CaseState.held:  # held: replayed after the hold began
            _advance(d, s["case_id"], path, CaseState.consolidating)
        tasks = s["tasks"]

        run_ids = [r["run_id"] for r in rec.runs_for_case(d.pool, s["case_id"]) if r["round"] == s["round"]]
        revision = s.get("revision") or {}
        revision = revision if revision.get("round") == s["round"] else {}  # this round's revision plan, if any
        later = s["round"] > 1  # after round 1: this round's own tasks, and the previous version as the basis
        mine = {k: t for k, t in tasks.items() if not later or t["run_id"] in run_ids}
        superseded = {t.get("rerun_of") for t in mine.values()}
        reused = [k for k, t in tasks.items() if k not in mine and k not in superseded and TaskState(t["state"]).settled]

        def build(attempt):
            return m.ConsolidationRun(
                command="consolidation.run", run_id=s["run_id"], case_id=s["case_id"], round=s["round"], attempt=attempt,
                run_ids=run_ids, dispatch_ids=s["dispatch_ids"], revision_id=revision.get("revision_id"),
                tasks=[m.TaskRef(task_id=k, status=t["state"], result_key=t["result_key"], rerun_of=t.get("rerun_of"))
                       for k, t in mine.items() if TaskState(t["state"]).settled],
                failed_tasks=[m.FailedTask(task_id=k, reason=t["reason"]) for k, t in tasks.items() if t["state"] == TaskState.failed],
                reused_task_ids=reused if later else [], open_questions=s["open_question_ids"],
                feedback_key=revision.get("feedback_key"), feedback_ids=revision.get("feedback_ids", []),
                previous_outputs=[m.Output(kind=o["kind"], key=o["key"]) for o in s.get("outputs") or []] if later else [],
                outputs=["brd", "erd"], deadline=minutes(d.config.limits.thresholds.consolidation_deadline_minutes))

        def check(cmd, reply):
            if isinstance(reply, m.ConsolidationFailed):
                return _reported(cmd, reply, "case_id", "round")
            if isinstance(reply, m.ConsolidationHeld):
                return Failure(ReasonCode.invalid_reply, p) if (p := _ids_problem(cmd, reply, "case_id", "round")) else None
            if not isinstance(reply, m.ConsolidationCompleted):
                return Failure(ReasonCode.invalid_reply, f"expected consolidation.completed, got {type(reply).__name__}")
            if reply.final:
                return Failure(ReasonCode.invalid_reply, "consolidation.run answered with a final version")
            p = _ids_problem(cmd, reply, "case_id", "run_id") or outputs_problem(reply.outputs)
            return Failure(ReasonCode.invalid_reply, p) if p else None

        reply, failure = with_retries(s, ("consolidation.run", s["round"], s["cycle"]), build, d.layers.consolidation.run,
                                      check, failure_key=_key(s["case_id"], "consolidation", s["round"], s["cycle"]),
                                      run_id=s["run_id"], step_name="consolidation")
        if failure:
            rec.set_case_state(d.pool, s["case_id"], CaseState.failed)
            return {"status": "failed"}
        return _after_consolidation(s, reply)

    def _after_consolidation(s, reply):
        """A completed draft moves on to publishing; a hold stops the round and asks the class owner (arrow 10)."""
        if isinstance(reply, m.ConsolidationHeld):
            if rec.get_case(d.pool, s["case_id"])["state"] != CaseState.held:  # already held: replayed after a crash
                rec.set_case_state(d.pool, s["case_id"], CaseState.held)
            return {"hold": {"hold_id": reply.hold_id, "round": reply.round, "decided": [],
                             "findings": [{"finding_id": f.finding_id, "class": str(f.class_)} for f in reply.findings]}}
        update = {"outputs": [o.model_dump(mode="json") for o in reply.outputs], "review_pack_key": reply.review_pack_key,
                  "provenance_key": reply.provenance_key, "cycle": s["cycle"] + 1, "hold": None,
                  "policy_flags": [{"req_id": f.req_id, "policy_id": f.policy_id, "mark": f.mark and str(f.mark)}
                                   for f in reply.policy_flags]}
        check_update(update)  # before the state moves on, so a bad reply can never leave the case half-way
        _advance(d, s["case_id"], [CaseState.consolidating, CaseState.publishing_draft], CaseState.publishing_draft)
        return update

    # --- steps 7a-7d: a Guardrails hold (§4.10, arrows 10-13) ------------------------------------------
    def _owners(hold: dict) -> dict[str, list[dict]]:
        """The findings by the role that owns their class (configuration), in finding order."""
        out: dict[str, list[dict]] = {}
        for f in hold["findings"]:
            out.setdefault(d.config.stopping_classes[f["class"]].owner_role, []).append(f)
        return out

    @node("hold")
    def hold(s):
        h, case_id = s["hold"], s["case_id"]
        role, findings = next((r, fs) for r, fs in _owners(h).items() if r not in h["decided"])
        cmd = m.GuardrailReviewRequest(command="guardrail.review.request", case_id=case_id, round=h["round"],
                                       hold_id=h["hold_id"], owner_role=role, channels=[m.Channel(type="inbox", target=f"role:{role}")],
                                       finding_ids=[f["finding_id"] for f in findings], classes=sorted({f["class"] for f in findings}),
                                       deadline=d.clock() + timedelta(days=d.config.limits.review.escalate_days))
        for attempt in range(1, d.config.limits.task.attempts + 1):  # arrow 11, through the owner's channels
            key = _key(case_id, "guardrail.review.request", h["hold_id"], role, attempt)
            if rec.get_failure(d.pool, key):
                continue
            with tracing.span("orchestrator.hold_post_attempt", case_id=case_id, attempt=attempt) as span:
                try:
                    _call(d, s, ("guardrail.review.request", h["hold_id"], role), cmd.model_copy(update={"attempt": attempt}),
                          d.layers.guardrail_owner.post, post=True, give_up_at=call_deadline())
                    failed = None
                except (DeadlineMissed, LayerError) as e:
                    failed = e
                    span.fail(ReasonCode.deadline_missed if isinstance(e, DeadlineMissed) else ReasonCode.internal_error)
            if failed is None:
                break
            rec.record_failure(d.pool, case_id, s["run_id"], None, step="hold_post", detail=str(failed), checkpoint=None, key=key,
                               reason=ReasonCode.deadline_missed if isinstance(failed, DeadlineMissed) else ReasonCode.internal_error)
        else:
            return {"status": "failed"}  # the case stays held until a person resumes it
        # The runner accepts the owner's decision and passes only IDs and fix/allow; the comments stay with the owner's record.
        interrupt({"kind": "hold", "case_id": case_id, "hold_id": h["hold_id"], "round": h["round"], "owner_role": role,
                   "finding_ids": cmd.finding_ids, "classes": [str(c) for c in cmd.classes], "choices": ["fix", "allow"]})
        return {"hold": h | {"decided": h["decided"] + [role]}}

    def route_hold(s):
        if s.get("status") == "failed":
            return END
        return "hold" if set(_owners(s["hold"])) - set(s["hold"]["decided"]) else "resume_consolidation"

    @node("resume_consolidation")
    def resume_consolidation(s):
        h, case_id = s["hold"], s["case_id"]
        wanted = [f["finding_id"] for f in h["findings"]]

        def build(attempt):  # arrow 13: the owner's decisions, fetched from where they are kept, only to be forwarded
            one_call = d.clock() + timedelta(seconds=d.config.limits.tool.timeout_seconds)
            decided = _timed(lambda _: d.layers.guardrail_owner.decision(case_id, h["hold_id"]), None, one_call, d.clock)
            if not isinstance(decided, m.GuardrailReviewDecided) or decided.hold_id != h["hold_id"] or \
                    sorted(x.finding_id for x in decided.decisions) != sorted(wanted):
                raise InvalidReply(f"the owner's record of {h['hold_id']} does not decide each finding once")
            return m.ConsolidationResume(command="consolidation.resume", case_id=case_id, round=h["round"], attempt=attempt,
                                         hold_id=h["hold_id"], decisions=decided.decisions,
                                         deadline=minutes(d.config.limits.thresholds.consolidation_deadline_minutes))

        def check(cmd, reply):
            if isinstance(reply, m.ConsolidationFailed):
                return _reported(cmd, reply, "case_id", "round")
            if isinstance(reply, m.ConsolidationHeld):
                return Failure(ReasonCode.invalid_reply, p) if (p := _ids_problem(cmd, reply, "case_id", "round")) else None
            if not isinstance(reply, m.ConsolidationCompleted) or reply.final:
                return Failure(ReasonCode.invalid_reply, "expected consolidation.completed for the round")
            p = _ids_problem(cmd, reply, "case_id") or outputs_problem(reply.outputs)
            return Failure(ReasonCode.invalid_reply, p) if p else None

        if rec.get_case(d.pool, case_id)["state"] == CaseState.held:  # otherwise replayed after it moved on
            rec.set_case_state(d.pool, case_id, CaseState.consolidating)
        reply, failure = with_retries(s, ("consolidation.resume", h["hold_id"]), build, d.layers.consolidation.resume, check,
                                      failure_key=_key(case_id, "consolidation.resume", h["hold_id"]), run_id=s["run_id"],
                                      step_name="consolidation_resume")
        if failure:
            rec.set_case_state(d.pool, case_id, CaseState.failed)
            return {"status": "failed"}
        return _after_consolidation(s, reply)

    # --- steps 7e-7f, 11a-11b, 15a-15b: publishing ----------------------------------------------
    def _publish(s, mode: str):
        # §4.11: a version is written once; the approved version is a new one, written from the approved draft
        version = "final" if mode == "closed" else s.get("version", 0) + 1
        docs = [m.DocumentToPublish(kind=o["kind"], doc_id=ids.doc_id(o["kind"], s["case_id"]), version=version, key=o["key"],
                                    renditions=o["renditions"], content_sha256=o.get("content_sha256")) for o in s["outputs"]]

        def build(attempt):
            return m.PublishRequest(command="publish.request", case_id=s["case_id"], round=s["round"], mode=mode,
                                    attempt=attempt, documents=docs, destinations=["document_repository"],
                                    classification="internal", deadline=call_deadline())

        def check(cmd, reply):
            if isinstance(reply, m.PublishFailed):
                return _reported(cmd, reply, "case_id")
            if not isinstance(reply, m.PublishCompleted):
                return Failure(ReasonCode.invalid_reply, f"expected publish.completed, got {type(reply).__name__}")
            if p := _ids_problem(cmd, reply, "case_id", "mode", "round"):
                return Failure(ReasonCode.invalid_reply, p)
            if sorted(p.kind for p in reply.published) != sorted(doc.kind for doc in cmd.documents) and not reply.failed:
                return Failure(ReasonCode.invalid_reply, "publish.completed does not list every document")
            status = {"draft": "draft", "approved": "approved", "closed": "closed_not_approved"}[cmd.mode]
            asked = {doc.kind: doc for doc in cmd.documents}
            for p in reply.published:
                doc = asked[p.kind]
                # a draft is the file itself; the approved version is a new file, so it has a hash of its own
                same_file = cmd.mode == "draft" or not isinstance(doc.version, int)
                if p.status != status or (isinstance(doc.version, int) and p.version != doc.version) or not p.content_sha256 or \
                        (same_file and doc.content_sha256 and p.content_sha256 != doc.content_sha256):
                    return Failure(ReasonCode.invalid_reply, f"{p.kind} published as version {p.version}, {p.status}; "
                                                             f"asked for {doc.version}, {status}, with its hash")
            if reply.failed:
                return Failure(ReasonCode.tool_error, f"{len(reply.failed)} destination(s) failed")
            return None

        reply, failure = with_retries(s, ("publish.request", mode, s["round"], s["cycle"]), build, d.layers.publisher.publish,
                                      check, failure_key=_key(s["case_id"], "publish", mode, s["round"], s["cycle"]),
                                      step_name="publish")
        return None if failure else reply  # recorded; a draft still goes to review (§4.11), a final version waits

    @node("publish_draft")
    def publish_draft(s):
        reply = _publish(s, "draft")
        # A failed draft publish still goes to review: the reviewer reads the outputs from the case store (§4.11)
        return {"published": [p.model_dump(mode="json") for p in reply.published] if reply else [],
                "version": s.get("version", 0) + 1}

    # --- steps 8-9: the review, the only place a person decides (besides a Guardrails hold) ------------
    @node("review")
    def review(s):
        review_id = f"rev-{s['case_id']}-r{s['round']}"
        rounds_left = d.config.limits.case.review_rounds - s["round"]
        cmd = m.ReviewRequest(
            command="review.request", run_id=s["run_id"], case_id=s["case_id"], review_id=review_id, round=s["round"],
            reviewer_role="requirement_owner", channels=[m.Channel(**c) for c in d.config.channels["review"]],
            outputs=[m.Output(kind=o["kind"], key=o["key"]) for o in s["outputs"]], review_pack_key=s["review_pack_key"],
            published=s["published"], open_question_ids=s["open_question_ids"], policy_flags=s["policy_flags"],
            failed_tasks=[m.FailedTask(task_id=k, reason=t["reason"]) for k, t in s["tasks"].items()
                          if t["state"] == TaskState.failed],
            changes_since_last_round=None, rounds_left=rounds_left, feedback_types=list(d.config.feedback_types),
            choices=["approved", "rejected", "closed"] if rounds_left > 0 else ["approved", "closed"],
            deadline=d.clock() + timedelta(days=d.config.limits.review.escalate_days))
        for attempt in range(1, d.config.limits.task.attempts + 1):
            if rec.get_failure(d.pool, _key(s["case_id"], "review.request", review_id, s["cycle"], attempt)):
                continue  # recorded as failed before the process stopped: never posted again
            cmd = cmd.model_copy(update={"attempt": attempt})
            with tracing.span("orchestrator.review_post_attempt", case_id=s["case_id"], run_id=s["run_id"], attempt=attempt) as span:
                try:
                    _call(d, s, ("review.request", review_id, s["cycle"]), cmd, d.layers.review_channel.post_review, post=True,
                          give_up_at=call_deadline())
                    failed = None
                except (DeadlineMissed, LayerError) as e:
                    failed = e
                    span.fail(ReasonCode.deadline_missed if isinstance(e, DeadlineMissed) else ReasonCode.internal_error)
            if failed is None:
                break
            rec.record_failure(d.pool, s["case_id"], s["run_id"], None, step="review_post",
                               reason=ReasonCode.deadline_missed if isinstance(failed, DeadlineMissed) else ReasonCode.internal_error,
                               detail=str(failed), checkpoint=None, key=_key(s["case_id"], "review.request", review_id, s["cycle"], attempt))
        else:
            return {"status": "failed"}  # the case stays in publishing_draft until a person resumes it
        _advance(d, s["case_id"], [CaseState.awaiting_review], CaseState.awaiting_review)
        # The runner accepts the decision and passes only its IDs and type; the review service keeps the text.
        decision = interrupt({"kind": "review", "case_id": s["case_id"], "review_id": review_id, "run_id": s["run_id"],
                              "round": s["round"], "reviewer_role": "requirement_owner", "choices": cmd.choices,
                              "channels": [c.type for c in cmd.channels]})
        if decision.get("kind") == "package":  # a new package closes this review as superseded (§4.6)
            return {"review": {"review_id": review_id, "decision": "superseded"}, "incoming": decision["envelope"]}
        return {"review": decision,
                "feedback_keys": s["feedback_keys"] + ([decision["feedback_key"]] if decision.get("feedback_key") else [])}

    def route_review(s):
        if s.get("status") == "failed":
            return END
        return {"approved": "context_update", "closed": "finalize", "rejected": "revise",
                "superseded": "new_package"}[s["review"]["decision"]]

    # --- steps 12-13: a rejection becomes a revision plan, carried out as a new round (§4.8) -----------------
    @node("revise")
    def revise(s):
        case_id, old_review = s["case_id"], s["review"]
        round_ = s["round"] + 1
        revision_id = f"rvp-{case_id}-r{round_}"
        runs = rec.runs_for_case(d.pool, case_id)
        mine = [r["run_id"] for r in runs if r["round"] == round_ and r["started_by"] == "revision.plan"]
        run_id = mine[0] if mine else ids.run_id(case_id, len(runs) + 1)  # replayed after a crash: the same run
        if logged := _logged_command(d, s, ("revision.plan", revision_id)):  # posted before a crash: the same plan again
            plan = m.RevisionPlan.model_validate(logged)
        _advance(d, case_id, [CaseState.revising], CaseState.revising)
        feedback_key = old_review.get("feedback_key") or f"case/{case_id}/reviews/{old_review['review_id']}.json"
        if not logged:
            provenance, problem = None, None
            for attempt in range(1, d.config.limits.task.attempts + 1):  # the provenance index: IDs only (consolidation K10)
                one_call = d.clock() + timedelta(seconds=d.config.limits.tool.timeout_seconds)
                try:
                    provenance = _timed(lambda _: d.layers.consolidation.provenance(case_id, s["provenance_key"]), None, one_call, d.clock)
                    break
                except (DeadlineMissed, LayerError) as e:
                    problem = e
                    rec.record_failure(d.pool, case_id, None, None, step="revision", detail=str(e), checkpoint=None,
                                       reason=ReasonCode.deadline_missed if isinstance(e, DeadlineMissed) else ReasonCode.internal_error,
                                       key=_key(case_id, "provenance", revision_id, attempt))
            if provenance is None:
                return {"status": "failed"}  # §4.3: revising is left only for consolidating; a person resumes it
            superseded = {t.get("rerun_of") for t in s["tasks"].values()}
            failed = [k for k, t in s["tasks"].items() if t["state"] == TaskState.failed and k not in superseded]
            plan = revision.build_plan(case_id=case_id, round_=round_, review_id=old_review["review_id"],
                                       feedback=old_review.get("feedback", []), provenance=provenance,
                                       tasks={k: t["agent"] for k, t in s["tasks"].items()}, config=d.config,
                                       channels=d.config.channels["review"], failed=failed)
            plan = plan.model_copy(update={"deadline": call_deadline()})
            _call(d, s, ("revision.plan", revision_id), plan, d.layers.review_channel.post_plan, post=True,
                  give_up_at=call_deadline())  # arrow 19: posted before anything runs
        rec.add_run(d.pool, run_id, case_id, round_=round_, started_by="revision.plan")
        tasks = dict(s["tasks"])
        reruns = [x for x in plan.actions if x.action == "rerun_task"]
        new_id = {a.targets["task_ids"][0]: a.new_task_id for a in reruns}
        for a in reruns:  # arrow 20
            old = a.targets["task_ids"][0]
            deps = [new_id.get(dep, dep) for dep in tasks[old]["depends_on"]]  # on the re-run of a dependency sent again
            state = TaskState.ready if all(TaskState(tasks[dep]["state"]).settled for dep in deps if dep in tasks) and \
                not any(dep in new_id.values() for dep in deps) else TaskState.waiting
            tasks[a.new_task_id] = {"agent": tasks[old]["agent"], "run_id": run_id, "depends_on": deps, "state": str(state),
                                    "attempts": 0, "result_key": None, "reason": None, "settled": None, "rerun_of": old,
                                    "feedback_ids": a.feedback_ids, "feedback_key": feedback_key if a.feedback_ids else None}
            rec.upsert_task(d.pool, a.new_task_id, run_id, case_id, agent=tasks[old]["agent"], depends_on=deps, state=state,
                            rerun_of=old)
        state = {"round": round_, "run_id": run_id, "tasks": tasks, "open_question_ids": s["open_question_ids"],
                 "dispatch_ids": s["dispatch_ids"],
                 "revision": {"revision_id": revision_id, "run_id": run_id, "feedback_key": feedback_key, "round": round_,
                              "feedback_ids": [f["feedback_id"] for f in old_review.get("feedback", [])]}}
        for a in (x for x in plan.actions if x.action == "revise_context"):  # arrows 21-22
            def build(attempt, a=a):
                return m.ContextRevise(command="context.revise", run_id=run_id, case_id=case_id, round=round_, attempt=attempt,
                                       revision_id=revision_id, action_id=a.action_id, feedback_ids=a.feedback_ids,
                                       feedback_key=feedback_key, scope=a.scope, task_ids_in_use=sorted(state["tasks"]),
                                       deadline=minutes(d.config.limits.thresholds.context_run_deadline_minutes))

            reply, failure = with_retries(s, ("context.revise", revision_id, a.action_id), build, d.layers.context.revise,
                                          dispatch_check, failure_key=f"{run_id}:revise:{a.action_id}", run_id=run_id,
                                          step_name="context_revise")
            if failure:
                rec.set_run_state(d.pool, run_id, RunState.failed)
                return {"status": "failed"}
            added = add_dispatch(s | state, run_id, reply, dict(state["tasks"]))
            if added.get("status") == "failed":
                return added
            state |= added
        new = [k for k, t in state["tasks"].items() if t["run_id"] == run_id]
        rec.set_run_state(d.pool, run_id, RunState.agents_running if new else RunState.tasks_closed)
        return state

    # --- steps 10-11: approved results become context and past data ----------------------------------
    @node("context_update")
    def context_update(s):
        path = [CaseState.updating_context, CaseState.publishing_final]
        _advance(d, s["case_id"], path, CaseState.updating_context)

        def build(attempt):
            return m.ContextUpdate(command="context.update", run_id=s["run_id"], case_id=s["case_id"], attempt=attempt,
                                   review_id=s["review"]["review_id"],
                                   approved_outputs=[m.Output(kind=o["kind"], key=o["key"]) for o in s["outputs"]],
                                   task_results=[t["result_key"] for t in s["tasks"].values() if t["result_key"]],
                                   feedback_keys=s["feedback_keys"],
                                   deadline=minutes(d.config.limits.thresholds.context_update_deadline_minutes))

        def check(cmd, reply):
            if isinstance(reply, m.ContextFailed):
                return _reported(cmd, reply, "case_id", "run_id")
            if not isinstance(reply, m.ContextUpdated):
                return Failure(ReasonCode.invalid_reply, f"expected context.updated, got {type(reply).__name__}")
            if p := _ids_problem(cmd, reply, "case_id", "review_id", "run_id"):
                return Failure(ReasonCode.invalid_reply, p)
            if set(reply.updated) != {"case_context", "past_data"}:  # §4.2 step 10: an approval updates both
                return Failure(ReasonCode.invalid_reply, f"context.updated lists {sorted(reply.updated)}, not both")
            return None

        reply, failure = with_retries(s, ("context.update", s["review"]["review_id"]), build, d.layers.context.update, check,
                                      failure_key=_key(s["case_id"], "context.update", s["review"]["review_id"]),
                                      run_id=s["run_id"], step_name="context_update")
        if failure:
            rec.set_case_state(d.pool, s["case_id"], CaseState.failed)
            return {"status": "failed"}
        _advance(d, s["case_id"], path, CaseState.publishing_final)

    # --- steps 14-15: a closed case is finalised as it stands ------------------------------------------
    @node("finalize")
    def finalize(s):
        path = [CaseState.closing, CaseState.publishing_final]
        _advance(d, s["case_id"], path, CaseState.closing)
        review_id = s["review"]["review_id"]

        def build(attempt):
            # The close reason stays with the review service; it is fetched (one bounded call) only to be forwarded.
            one_call = d.clock() + timedelta(seconds=d.config.limits.tool.timeout_seconds)
            decided = _timed(lambda _: d.layers.review_channel.decision(s["case_id"], review_id), None, one_call, d.clock)
            if not (getattr(decided, "review_id", None) == review_id and getattr(decided, "decision", None) == "closed"
                    and getattr(decided, "close_reason", None)):
                raise InvalidReply(f"the review service's record of {review_id} is not a closing decision with a reason")
            return m.ConsolidationFinalize(command="consolidation.finalize", case_id=s["case_id"], round=s["round"],
                                           attempt=attempt, review_id=review_id, reason=decided.close_reason,
                                           closed_by=m.ClosedBy(person_id=s["review"]["decided_by"], role=s["review"]["role"]),
                                           basis=[m.Output(kind=o["kind"], key=o["key"]) for o in s["outputs"]],
                                           deadline=minutes(d.config.limits.thresholds.consolidation_deadline_minutes))

        def check(cmd, reply):
            if isinstance(reply, m.ConsolidationFailed):
                return _reported(cmd, reply, "case_id", "round")
            if not isinstance(reply, m.ConsolidationCompleted) or not reply.final:
                return Failure(ReasonCode.invalid_reply, "expected the final consolidation.completed")
            p = _ids_problem(cmd, reply, "case_id") or outputs_problem(reply.outputs)
            return Failure(ReasonCode.invalid_reply, p) if p else None

        reply, failure = with_retries(s, ("consolidation.finalize", s["round"]), build, d.layers.consolidation.finalize, check,
                                      failure_key=_key(s["case_id"], "consolidation.finalize", s["round"]), step_name="finalize")
        if failure:
            rec.set_case_state(d.pool, s["case_id"], CaseState.failed)
            return {"status": "failed"}
        _advance(d, s["case_id"], path, CaseState.publishing_final)
        return {"outputs": [o.model_dump(mode="json") for o in reply.outputs]}

    @node("publish_final")
    def publish_final(s):
        mode = "approved" if s["review"]["decision"] == "approved" else "closed"
        reply = _publish(s, mode)
        if reply is None:
            return {"status": "failed"}  # recorded; the case waits in publishing_final for a person (like a failed archive)
        _advance(d, s["case_id"], [CaseState.archiving], CaseState.archiving)
        return {"published": [p.model_dump(mode="json") for p in reply.published],
                "version": s.get("version", 0) + 1 if mode == "approved" else s.get("version", 0)}

    # --- steps 16-17: the case archive, written once ---------------------------------------------------
    @node("archive")
    def archive(s):
        final = CaseState.done if s["review"]["decision"] == "approved" else CaseState.closed

        def build(attempt):
            return m.ArchiveWrite(command="archive.write", case_id=s["case_id"], final_status=final, attempt=attempt,
                                  final_outputs=[m.Output(kind=o["kind"], key=o["key"]) for o in s["outputs"]],
                                  include=ARCHIVE_INCLUDE, classification="internal", deadline=call_deadline())

        def check(cmd, reply):
            if not isinstance(reply, m.ArchiveWritten) or (_ids_problem(cmd, reply, "case_id", "final_status")):
                return Failure(ReasonCode.invalid_reply, "expected archive.written for this case")
            return None

        reply, failure = with_retries(s, ("archive.write", s["round"], s["cycle"]), build, d.layers.archive.write, check,
                                      failure_key=_key(s["case_id"], "archive", s["round"], s["cycle"]), step_name="archive")
        if failure:
            return {"status": "failed"}  # §4.3: archiving is left only on archive.written; it stays there for a person
        _advance(d, s["case_id"], [final], final)
        return {"status": str(final), "archive_key": reply.archive_key}

    g = StateGraph(State)
    for fn in (intake, new_package, context_run, run_agents, consolidate, hold, resume_consolidation, publish_draft, review, revise,
               context_update, finalize, publish_final, archive):
        g.add_node(fn.__name__, fn)
    stop_if_failed = lambda nxt: (lambda s: END if s.get("status") == "failed" else nxt)  # noqa: E731
    g.add_edge(START, "intake")
    g.add_edge("intake", "context_run")
    g.add_conditional_edges("context_run", stop_if_failed("run_agents"), ["run_agents", END])
    g.add_edge("run_agents", "consolidate")
    after_consolidation = lambda s: END if s.get("status") == "failed" else ("hold" if s.get("hold") else "publish_draft")  # noqa: E731
    g.add_conditional_edges("consolidate", after_consolidation, ["publish_draft", "hold", END])
    g.add_conditional_edges("hold", route_hold, ["hold", "resume_consolidation", END])
    g.add_conditional_edges("resume_consolidation", after_consolidation, ["publish_draft", "hold", END])
    g.add_edge("publish_draft", "review")
    g.add_conditional_edges("review", route_review, ["context_update", "finalize", "revise", "new_package", END])
    g.add_edge("new_package", "context_run")
    g.add_conditional_edges("revise", stop_if_failed("run_agents"), ["run_agents", END])
    g.add_conditional_edges("context_update", stop_if_failed("publish_final"), ["publish_final", END])
    g.add_conditional_edges("finalize", stop_if_failed("publish_final"), ["publish_final", END])
    g.add_conditional_edges("publish_final", stop_if_failed("archive"), ["archive", END])
    g.add_edge("archive", END)
    return g
