"""The Agent interface: the agent shell, the same code for every agent (multi-agent-layer-spec.md §2; plan Task A.3).

`Agent.run(agent_run) -> AgentCompleted` is final. It runs the shell components in a fixed order:
  A1 task_intake -> A2 working_context -> A3 step_runner (each plan step through the capability registry) ->
  A6 reply_builder -> A7 reply_check (one repair) -> A8 result_writer,
with A4 budget_meter, A5 checkpoint_store and A9 trace_emitter throughout. A subclass implements only the hooks:
`definition()`, `build_reply(r)` and, optionally, `extra_checks(draft, r)`. Defining `run` or any shell component in a
subclass is a TypeError when the class is created. The plan is the definition's: a model's output never chooses the
next step or a tool; skip_if and repeat_if are code conditions on step outputs (§1.2, §2.3)."""
import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pydantic import ValidationError

from reqagent.agents.schemas import (RESULT_MODELS, AgentCheckpoint, AgentDefinition, AgentRunIn, CheckpointState, FailedCheck,
                                     IntakeRecord, Refusal, ReplyCheckResult, StepEntry, StepResult, WorkingContext)
from reqagent.capabilities.base import BudgetMeter, CapabilityFailed, Ctx, Services
from reqagent.capabilities.rules import condition, resolve, source_texts
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode, SpanStatus
from reqagent.identity.grants import GrantRefused
from reqagent.observability import tracing

SHELL_ORDER = ("task_intake", "working_context", "step_runner", "reply_builder", "reply_check", "result_writer")
FINAL = {"run", "_task_intake", "_working_context", "_step_runner", "_run_step", "_call", "_checkpoint", "_reply",
         "_reply_builder", "_reply_check", "_result_writer", "_failed", "_span", "_resume_point"}
TOOL_CALLS = {"case.search", "past_data.search", "live_system.read", "public_sources.search", "public_sources.fetch",
              "policy_registry.read", "knowledge.search"}
STRUCTURED = "structured"
CHECKPOINT = re.compile(r"/(\d+)-(S\w+?)(?:-(\d+))?\.json$")


class Refused(Exception):
    def __init__(self, detail: str, why: str):
        super().__init__(f"{detail}: {why}")
        self.refusal = Refusal(detail=detail, why=why)


class StepFailed(Exception):
    def __init__(self, reason: ReasonCode | str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = ReasonCode(reason), detail


@dataclass
class ReplyInputs:
    """What build_reply and extra_checks see: the step results, the working context and the definition."""
    steps: dict[str, StepResult]
    wc: WorkingContext
    definition: AgentDefinition
    ctx: Ctx = field(repr=False)

    def ran(self, step_id: str) -> bool:
        s = self.steps.get(step_id)
        return s is not None and s.status in ("ok", "repeated")

    def output(self, step_id: str) -> dict | None:
        """The step's output, or None when it was skipped or never ran."""
        return self.steps[step_id].output if self.ran(step_id) else None

    def evidence_ids(self) -> list[str]:
        return [p.part_id for p in self.wc.evidence if p.role == "evidence"]

    def mapped(self) -> dict:
        """The definition's reply_map, for the entries that are paths (A6)."""
        scope = _scope(self.wc, self.steps, self.ctx)
        out: dict = {}
        for target, expr in self.definition.reply_map.items():
            try:
                value = resolve(expr, scope)
            except ValueError:
                continue  # prose in the spec's own examples; a hook fills those
            if value is not None:
                _set(out, target, value)
        return out


def _set(d: dict, dotted: str, value) -> None:
    *head, last = dotted.split(".")
    for k in head:
        d = d.setdefault(k, {})
    d[last] = value


def _scope(wc: WorkingContext, steps: dict[str, StepResult], ctx: Ctx) -> dict:
    scope = {"working_context": wc.model_dump(mode="json"), "evidence_ids": list(ctx.evidence_ids),
             "task": {"tools": list(ctx.tools)}}  # a step may be skipped when the task doesn't carry its tool
    for sid, r in steps.items():
        scope[sid] = {"input": r.input, "output": r.output if r.status in ("ok", "repeated") else None, "status": r.status}
    return scope


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _min_limits(given: m.Limits, d: AgentDefinition) -> m.Limits:
    """The smaller of the task's limits and the definition's (the inner limit is never larger, §4.7)."""
    own = d.limits

    def low(a, b):
        return min(a, b) if isinstance(b, int) else a

    return m.Limits(llm_calls=low(given.llm_calls, own.llm_calls), loops=low(given.loops, own.loops),
                    tool_calls={t: low(n, own.tool_calls.get(t)) for t, n in given.tool_calls.items()})


class Agent(ABC):
    """Every agent extends this. Implement definition() and build_reply(); the shell does everything else."""

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        clash = FINAL & set(vars(cls))
        if clash:
            raise TypeError(f"{cls.__name__} may not define {', '.join(sorted(clash))}: the agent shell is fixed")

    def __init__(self, services: Services, *, definition: AgentDefinition | None = None, is_paused=lambda agent_id: False):
        self.services = services
        self.spec = definition or self.definition()
        self.is_paused = is_paused

    # --- hooks -------------------------------------------------------------------------------------------------------
    @abstractmethod
    def definition(self) -> AgentDefinition:
        """The agent's definition (section 3)."""

    @abstractmethod
    def build_reply(self, r: ReplyInputs) -> dict:
        """A6: the result document's own fields (status, answer, verdicts, sources, policy_results, question) from the
        step results. The shell adds task_id, agent, version, steps, search_record, usage, attempts, checks, times."""

    def extra_checks(self, draft: dict, r: ReplyInputs) -> list[FailedCheck]:
        """A7: checks of this agent's own, run after the common ones."""
        return []

    # --- the shell (final) ---------------------------------------------------------------------------------------------
    def run(self, cmd: m.AgentRun) -> m.AgentCompleted:
        run = cmd if isinstance(cmd, AgentRunIn) else AgentRunIn.model_validate(cmd.model_dump())
        ctx = None
        with tracing.span(f"agent.{self.spec.agent_id}", case_id=run.case_id, run_id=run.run_id, task_id=run.task_id,
                          agent_id=self.spec.agent_id, attempt=run.attempt) as task_span:
            try:
                intake, ctx, steps, prior = self._task_intake(run)
                if prior is not None:
                    return prior  # the same task and attempt again: answered before, so the same answer
                wc = self._working_context(run, intake, ctx, steps)
                steps = self._step_runner(wc, ctx, steps)
                draft, check = self._reply(wc, ctx, steps)
                reply = self._result_writer(draft, check, ctx, run)
            except Refused as r:
                reply = self._failed(run, ReasonCode.internal_error, f"{r.refusal.detail}: {r.refusal.why}", None)
            except StepFailed as f:
                reply = self._failed(run, f.reason, f.detail, ctx)
            except CapabilityFailed as f:  # a store or gateway refused the shell itself; past the deadline, that is why
                late = ctx is not None and ctx.now >= ctx.deadline
                reply = self._failed(run, ReasonCode.deadline_missed if late else f.reason, f.detail, ctx)
            if reply.status == m.TaskState.failed:
                task_span.fail(reply.reason)
            elif reply.status == m.TaskState.not_found:
                task_span.status(SpanStatus.not_found)
            if ctx is not None:
                try:
                    ctx.put(f"case/{run.case_id}/agents/{run.task_id}/completed/{run.attempt}.json", reply, "checkpoint_store",
                            write_once=False)
                except CapabilityFailed:
                    pass  # the grant ran out meanwhile; the reply still goes back
            return reply

    def _span(self, component: str, ctx: Ctx | None = None, run: AgentRunIn | None = None):
        ids_ = dict(case_id=ctx.case_id, run_id=ctx.run_id, task_id=ctx.task_id) if ctx else \
            dict(case_id=run.case_id, run_id=run.run_id, task_id=run.task_id)
        return tracing.span(f"agent.{self.spec.agent_id}.{component}", agent_id=self.spec.agent_id, **ids_)

    # A1 -----------------------------------------------------------------------------------------------------------
    def _task_intake(self, run: AgentRunIn):
        d, s = self.spec, self.services
        task = run.agent_task
        with self._span("task_intake", run=run) as sp:
            try:
                if run.agent != d.agent_id or task.agent != d.agent_id:
                    raise Refused("wrong_agent", f"the task is for {run.agent}")
                if task.need not in d.handles:
                    raise Refused("need_not_handled", f"{task.need} is not handled by {d.agent_id}")
                if extra := sorted(set(task.tools) - set(d.tools)):
                    raise Refused("tool_not_allowed", f"{', '.join(extra)} not in the definition")
                if task.reply_schema != d.reply_schema:
                    raise Refused("schema_mismatch", f"{task.reply_schema} is not {d.reply_schema}")
                if run.deadline is None or run.deadline <= s.clock() or run.limits is None:
                    raise Refused("no_time_or_limits", "the deadline has passed or is missing")
                try:
                    grant = s.permissions.identity.verify(run.access_grant, agent_id=d.agent_id, case_id=run.case_id,
                                                          task_id=run.task_id)
                except GrantRefused as e:
                    raise Refused("invalid_grant", e.reason) from None
                if sorted(grant.roles) != sorted(d.roles) or grant.definition_version != d.version:
                    raise Refused("invalid_grant", "the grant's roles or definition version are not the definition's")
                if d.status == "paused" or self.is_paused(d.agent_id):
                    raise Refused("agent_paused", f"{d.agent_id} is paused")
            except Refused as r:
                sp.fail(ReasonCode.internal_error)
                s.record_step(case_id=run.case_id, run_id=run.run_id, round_=None, component=f"agent.{d.agent_id}.task_intake",
                              input_={"task_id": run.task_id, "attempt": run.attempt},
                              output=r.refusal.model_dump(mode="json"), checks=None, reasoning=None, status="failed")
                raise
            limits = _min_limits(run.limits, d)
            ctx = Ctx(services=s, grant=grant, agent_id=d.agent_id, case_id=run.case_id, run_id=run.run_id, task_id=run.task_id,
                      attempt=run.attempt, deadline=min(run.deadline, grant.expires_at), tools=list(task.tools),
                      budget=BudgetMeter(limits, task_id=run.task_id),
                      evidence_ids=[p.part_id for p in task.evidence])
            ctx.require("read", "agent_directory", "task_intake", target=f"{d.agent_id}@{d.version}")
            done = f"case/{run.case_id}/agents/{run.task_id}/completed/{run.attempt}.json"
            if s.objects.exists(done):
                return None, ctx, {}, m.AgentCompleted.model_validate(ctx.get(done, "task_intake", resource="checkpoints"))
            resume, steps = self._resume_point(run, ctx)
            intake = IntakeRecord(task_id=run.task_id, run_id=run.run_id, case_id=run.case_id, agent=d.agent_id,
                                  definition_version=d.version, attempt=run.attempt, deadline=run.deadline, limits=limits,
                                  resume=resume, rerun_of=run.rerun_of, feedback_ids=run.feedback_ids, accepted_at=s.clock())
            ctx.record(f"agent.{d.agent_id}.task_intake", {"task_id": run.task_id, "attempt": run.attempt}, intake)
            return intake, ctx, steps, None

    def _resume_point(self, run: AgentRunIn, ctx: Ctx):
        """A5 load: the checkpoint named in resume_from, or else this task's latest from an earlier attempt."""
        order = [p.step_id for p in self.spec.plan]
        key = run.resume_from
        if key is None and run.attempt > 1:
            prefix = f"case/{run.case_id}/checkpoints/{run.task_id}/"
            found = [k for k in self.services.objects.list(prefix) if CHECKPOINT.search(k)]

            def rank(k):  # <attempt>-<step>[-<n>].json: the n-th checkpoint after that step in that attempt
                a, sid, n = CHECKPOINT.search(k).groups()
                return int(a), order.index(sid) if sid in order else -1, int(n or 1)

            key = max(found, key=rank) if found else None
        if key is None:
            return None, {}
        if not self.services.objects.exists(key):
            return {"missing": key}, {}  # starts from the beginning, and says so
        cp = AgentCheckpoint.model_validate(ctx.get(key, "task_intake"))
        saved = ctx.get(cp.state.step_results_key, "checkpoint_store")
        keep = order[:order.index(cp.after_step) + 1]
        steps = {sid: StepResult.model_validate(saved[sid]) for sid in keep if sid in saved}
        ctx.budget = BudgetMeter(ctx.budget.limits, usage=cp.state.usage, task_id=ctx.task_id)
        nxt = order[len(keep)] if len(keep) < len(order) else "reply_builder"
        ctx.last_checkpoint = m.Checkpoint(key=key, after_step=cp.after_step, next_step=nxt)
        return {"checkpoint_key": key, "after_step": cp.after_step, "next_step": nxt}, steps

    # A2 -----------------------------------------------------------------------------------------------------------
    def _working_context(self, run: AgentRunIn, intake: IntakeRecord, ctx: Ctx, steps) -> WorkingContext:
        d, task = self.spec, run.agent_task
        with self._span("working_context", ctx):
            ctx.require("read", "task", "working_context", task_id=ctx.task_id)
            ctx.require("read", "case_brief", "working_context", case_id=ctx.case_id)
            case = self.services.case_facts(ctx.case_id) or {}
            facts = {k: v for k, v in case.items() if k in ("account_id", "product_area", "region", "case_date")}  # these four only
            # the case's own, for the capabilities (M2, R5); a case that doesn't say is restricted: nothing reaches a model
            ctx.classification = case.get("classification") or "restricted"
            ctx.model_policy = case.get("model_policy") or "none"
            feedback = []
            if run.feedback_key and run.feedback_ids:
                doc = ctx.get(run.feedback_key, "working_context", resource="review_feedback")
                points = doc.get("feedback", doc) if isinstance(doc, dict) else doc
                feedback = [f for f in points if f.get("feedback_id") in run.feedback_ids]
            inputs = {k: v for k, v in task.inputs.items() if k != "question"}
            question = task.inputs.get("question") or (d.question_template or d.name).format_map(_Blank(inputs))
            limit = task.budget.get("max_evidence_parts") or (d.evidence_limits or {}).get("max_parts")
            evidence = task.evidence[:limit] if limit else task.evidence
            more = list((task.more_evidence or {}).get("part_ids", []))
            if len(evidence) < len(task.evidence):  # over the task's budget: kept in order, the rest named (evidence_truncated)
                more = [p.part_id for p in task.evidence[len(evidence):]] + more
            wc = WorkingContext(task_id=ctx.task_id, question=question, inputs=inputs, evidence=evidence,
                                more_evidence_ids=more, policies=task.policies, case_facts=facts, reviewer_feedback=feedback,
                                working_context_key=f"case/{ctx.case_id}/agents/{ctx.task_id}/working_context.json")
            ctx.evidence_ids = [p.part_id for p in evidence]
            ctx.account_id = facts.get("account_id")
            ctx.put(wc.working_context_key, wc, "checkpoint_store", write_once=False)
            ctx.record(f"agent.{d.agent_id}.working_context", {"task_id": ctx.task_id}, wc)
            return wc

    # A3 -----------------------------------------------------------------------------------------------------------
    def _step_runner(self, wc: WorkingContext, ctx: Ctx, steps: dict, *, start: str | None = None,
                     repair: list[dict] | None = None) -> dict[str, StepResult]:
        plan = self.spec.plan
        order = [p.step_id for p in plan]
        steps = dict(steps)
        i = order.index(start) if start else len(steps)  # resume: after the last step that finished
        extra: dict[str, dict] = {}  # step_id -> input added by an on_repeat back_to
        with self._span("step_runner", ctx):
            while i < len(plan):
                step = plan[i]
                if ctx.now >= ctx.deadline and not step.op:  # past the deadline only code steps still run
                    raise StepFailed(ReasonCode.deadline_missed, f"the deadline passed before {step.step_id}")
                ctx.step_id = step.step_id
                earlier = steps.get(step.step_id)
                result = self._run_step(step, wc, ctx, steps, extra.pop(step.step_id, {}),
                                        repair if (repair is not None and step.step_id == start) else None)
                if earlier is not None and result.status == "ok":  # it ran again: keep what each earlier run returned
                    result.earlier = earlier.earlier + [earlier.output or {}]
                    result.repeats, result.status = earlier.repeats + 1, "repeated"
                steps[step.step_id] = result
                if result.status == "failed":
                    raise StepFailed(result.reason.split(":")[0], f"{step.step_id}: {result.reason}")
                self._checkpoint(result, steps, wc, ctx)
                if step.repeat_if and result.status != "skipped" and condition(step.repeat_if, _scope(wc, steps, ctx)):
                    if ctx.budget.request("loop", step_id=step.step_id).allowed:
                        result.reason = f"repeat_if: {step.repeat_if}"
                        back = step.on_repeat.get("back_to") if isinstance(step.on_repeat, dict) else None
                        if back:
                            add = step.on_repeat.get("add_input", {})
                            extra[back] = resolve(add, _scope(wc, steps, ctx)) if add else {}
                            i = order.index(back)
                        continue  # the same step again, or back to an earlier one, within the loop limit
                    result.reason = (result.reason or "") + " loops used up, so the plan moves on"
                i += 1
            ctx.step_id = None
            return steps

    def _run_step(self, step, wc: WorkingContext, ctx: Ctx, steps: dict, extra: dict, repair) -> StepResult:
        started = ctx.now
        with tracing.span(f"agent.{self.spec.agent_id}.step.{step.step_id}", case_id=ctx.case_id, task_id=ctx.task_id,
                          agent_id=self.spec.agent_id) as sp:
            scope = _scope(wc, steps, ctx)
            target = dict(capability=step.capability, call=step.call or ("model.run" if step.prompt else "rules.check"),
                          op=step.op)
            if step.for_each:
                return self._for_each(step, scope, ctx, started, target, sp, repair)
            inputs = resolve(step.input_from, scope) | extra
            previous = steps.get(step.step_id)
            if previous is not None and isinstance(step.on_repeat, dict) and step.on_repeat.get("drop_filters"):
                groups = step.on_repeat["drop_filters"][:previous.repeats + 1]  # each repeat drops one more group
                inputs["filters"] = {k: v for k, v in inputs.get("filters", {}).items() if not any(k in g for g in groups)}
            if step.skip_if and condition(step.skip_if, scope | {"this": inputs}):
                sp.status(SpanStatus.skipped)
                return StepResult(step_id=step.step_id, **target, status="skipped", reason=f"skip_if: {step.skip_if}",
                                  input=inputs, started_at=started, finished_at=ctx.now)
            out, usage, error = self._call(step, inputs, ctx, repair)
            if error:
                sp.fail(error.reason)
                return StepResult(step_id=step.step_id, **target, status="failed", reason=f"{error.reason}: {error.detail}",
                                  input=inputs, usage=usage, started_at=started, finished_at=ctx.now)
            reasoning = out.pop("reasoning", None)
            if self._mode(step) != STRUCTURED:
                reasoning = None  # internal or off: reasoning is never stored
            return StepResult(step_id=step.step_id, **target, status="ok", input=inputs, output=out, reasoning=reasoning,
                              reasoning_ref=out.get("reasoning_ref") if reasoning else None, usage=usage,
                              started_at=started, finished_at=ctx.now)

    def _for_each(self, step, scope, ctx, started, target, sp, repair) -> StepResult:
        """One capability call per item (the Policy Agent's once-per-requirement step). Past the deadline, the items left
        are returned as `unchecked` instead of failing (D32)."""
        items = resolve(step.for_each, scope) or []
        merged: dict = {"items": [], "unchecked": []}
        usage = m.Usage()
        for n, item in enumerate(items):
            if ctx.now >= ctx.deadline:
                merged["unchecked"] = items[n:]
                break
            inputs = resolve(step.input_from, scope | {"item": item})
            ctx.step_id = f"{step.step_id}-{n + 1}"
            out, u, error = self._call(step, inputs, ctx, repair)
            usage = m.Usage(llm_calls=usage.llm_calls + u.llm_calls, loops=usage.loops,
                            tool_calls={t: usage.tool_calls.get(t, 0) + u.tool_calls.get(t, 0) for t in {*usage.tool_calls, *u.tool_calls}})
            if error:
                sp.fail(error.reason)
                return StepResult(step_id=step.step_id, **target, status="failed", reason=f"{error.reason}: {error.detail}",
                                  input={"items": items}, usage=usage, started_at=started, finished_at=ctx.now)
            merged["items"].append(out)
            for k, v in out.items():
                if isinstance(v, list):
                    merged.setdefault(k, []).extend(v)
        ctx.step_id = step.step_id
        return StepResult(step_id=step.step_id, **target, status="ok", input={"items": items}, output=merged, usage=usage,
                          started_at=started, finished_at=ctx.now)

    def _mode(self, step) -> str | None:
        if not step.prompt:
            return None
        tpl = self.services.templates.get(step.prompt) or {}
        return tpl.get("reasoning", {}).get("mode") or (step.reasoning.mode if step.reasoning else None)

    def _call(self, step, inputs: dict, ctx: Ctx, repair):
        if step.prompt:
            name, payload = "model.run", {"prompt": step.prompt, "step_input": inputs} | ({"repair_errors": repair} if repair else {})
        elif step.op:
            name, payload = "rules.check", {"op": step.op, **inputs}
        else:
            name, payload = step.call, inputs
        r = self.services.registry.call(name, payload, ctx=ctx, step_id=ctx.step_id or step.step_id)
        return (dict(r.output) if r.output is not None else None), r.usage, r.error

    # A5 -----------------------------------------------------------------------------------------------------------
    def _checkpoint(self, result: StepResult, steps: dict, wc: WorkingContext, ctx: Ctx) -> None:
        order = [p.step_id for p in self.spec.plan]
        with self._span("checkpoint_store", ctx):
            if result.reasoning and result.reasoning_ref:
                ctx.put(result.reasoning_ref, result.reasoning, "checkpoint_store", write_once=False)
            for item in (result.output or {}).get("items", []):  # for_each: each item's reasoning
                if item.get("reasoning") and item.get("reasoning_ref"):
                    ctx.put(item["reasoning_ref"], item["reasoning"], "checkpoint_store", write_once=False)
            steps_key = f"case/{ctx.case_id}/agents/{ctx.task_id}/steps.json"
            ctx.put(steps_key, {sid: r for sid, r in steps.items()}, "checkpoint_store", write_once=False)
            # create-only: a repeated or repaired step's checkpoint gets the next free key (1-S2.json, then 1-S2-2.json)
            key = ctx.new_key(ids.checkpoint_key(ctx.case_id, ctx.task_id, ctx.attempt, result.step_id))
            cp = AgentCheckpoint(task_id=ctx.task_id, attempt=ctx.attempt, after_step=result.step_id,
                                 state=CheckpointState(working_context_key=wc.working_context_key, step_results_key=steps_key,
                                                       usage=ctx.budget.usage))
            ctx.put(key, cp, "checkpoint_store")
            result.checkpoint_key = key
            i = order.index(result.step_id)
            ctx.last_checkpoint = m.Checkpoint(key=key, after_step=result.step_id,
                                               next_step=order[i + 1] if i + 1 < len(order) else "reply_builder")

    # A6 + A7 ---------------------------------------------------------------------------------------------------------
    def _reply(self, wc: WorkingContext, ctx: Ctx, steps: dict):
        draft = self._reply_builder(wc, ctx, steps)
        check = self._reply_check(draft, wc, ctx, steps)
        if check.passed:
            return draft, check
        model_steps = [p.step_id for p in self.spec.plan if p.prompt and steps.get(p.step_id) and steps[p.step_id].status != "skipped"]
        if not model_steps:
            raise StepFailed(ReasonCode.invalid_reply, "reply check failed: " + "; ".join(f.check for f in check.failed))
        last = model_steps[-1]  # repair once: the last model step again, with the failed checks, and the steps after it
        kept = {sid: r for sid, r in steps.items() if [p.step_id for p in self.spec.plan].index(sid) <
                [p.step_id for p in self.spec.plan].index(last)}
        steps = self._step_runner(wc, ctx, kept, start=last, repair=[f.model_dump() for f in check.failed])
        draft = self._reply_builder(wc, ctx, steps)
        check = self._reply_check(draft, wc, ctx, steps)
        if not check.passed:
            raise StepFailed(ReasonCode.invalid_reply, "reply check failed after one repair: " +
                             "; ".join(f"{f.check} ({f.detail})" for f in check.failed))
        return draft, check

    def _reply_builder(self, wc: WorkingContext, ctx: Ctx, steps: dict) -> dict:
        d = self.spec
        with self._span("reply_builder", ctx):
            body = self.build_reply(ReplyInputs(steps, wc, d, ctx))
            shell = dict(task_id=ctx.task_id, agent=d.agent_id, definition_version=d.version, attempts=ctx.attempt,
                         usage=ctx.budget.usage.model_dump(), finished_at=ctx.now.isoformat(),
                         steps=[StepEntry(step_id=r.step_id, status=r.status, repeats=r.repeats or None,
                                          reason=r.reason if r.status in ("skipped", "repeated") else None).model_dump(exclude_none=True)
                                for r in steps.values()],
                         reasoning_refs=_reasoning_refs(steps), search_record=_search_record(steps, body.get("search_record")))
            fields = RESULT_MODELS[d.reply_schema].model_fields  # only what the reply schema has: no invented fields
            draft = dict(body) | {k: v for k, v in shell.items() if k in fields}
            ctx.record(f"agent.{d.agent_id}.reply_builder", {"steps": list(steps)}, draft)
            return draft

    def _reply_check(self, draft: dict, wc: WorkingContext, ctx: Ctx, steps: dict) -> ReplyCheckResult:
        with self._span("reply_check", ctx) as sp:
            r = ReplyInputs(steps, wc, self.spec, ctx)
            results = common_checks(draft, r, self.services)
            failed = [FailedCheck(check=name, detail=detail) for name, (ok, detail) in results.items() if not ok]
            if not failed:
                failed += self.extra_checks(draft, r)
            check = ReplyCheckResult(passed=not failed, checks={k: ok for k, (ok, _) in results.items()} |
                                     {f.check: False for f in failed if f.check not in results}, failed=failed)
            if failed:
                sp.fail(ReasonCode.invalid_reply)
            ctx.record(f"agent.{self.spec.agent_id}.reply_check", {"checks": list(results)}, check,
                       status="ok" if check.passed else "failed")
            return check

    # A8 -----------------------------------------------------------------------------------------------------------
    def _result_writer(self, draft: dict, check: ReplyCheckResult, ctx: Ctx, run: AgentRunIn) -> m.AgentCompleted:
        d = self.spec
        with self._span("result_writer", ctx):
            model = RESULT_MODELS[d.reply_schema]
            doc = model.model_validate(draft | ({"checks": {"passed": check.passed, "failed": []}} if "checks" in model.model_fields else {}))
            key = ids.result_key(ctx.case_id, ctx.task_id)
            try:  # create-only (§2.11.1)
                ctx.put(key, doc.model_dump(mode="json", exclude_none=True), "result_writer")
            except FileExistsError:  # an earlier attempt wrote this task's result before its reply was lost: that one stands
                doc = model.model_validate(ctx.get(key, "result_writer"))
            ctx.require("emit", "orchestrator_events", "result_writer", task_id=ctx.task_id)
            reply = m.AgentCompleted(event="agent.completed", run_id=run.run_id, case_id=run.case_id, task_id=run.task_id,
                                     agent=d.agent_id, status=getattr(doc, "status", m.TaskState.answered),
                                     reply_schema=d.reply_schema, result_key=key,
                                     usage=ctx.budget.usage, finished_at=ctx.now)
            ctx.record(f"agent.{d.agent_id}.result_writer", {"result_key": key}, reply)
            return reply

    def _failed(self, run: AgentRunIn, reason: ReasonCode, detail: str, ctx: Ctx | None) -> m.AgentCompleted:
        """A failure: status failed, the reason code and the last checkpoint (§2.8, §8). The detail is in the step record."""
        reply = m.AgentCompleted(event="agent.completed", run_id=run.run_id, case_id=run.case_id, task_id=run.task_id,
                                 agent=run.agent, status=m.TaskState.failed, reason=reason,
                                 checkpoint=ctx.last_checkpoint if ctx else None,
                                 usage=ctx.budget.usage if ctx else m.Usage(), finished_at=self.services.clock())
        self.services.record_step(case_id=run.case_id, run_id=run.run_id, round_=None,
                                  component=f"agent.{self.spec.agent_id}.result_writer", input_={"task_id": run.task_id},
                                  output={"status": "failed", "reason": reason, "detail": detail}, checks=None,
                                  reasoning=None, status="failed")
        return reply


class _Blank(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _reasoning_refs(steps: dict[str, StepResult]) -> dict[str, str]:
    refs = {}
    for sid, r in steps.items():
        if r.status == "skipped" or not r.output:
            continue
        if r.reasoning_ref:
            refs[sid] = r.reasoning_ref
        for n, item in enumerate(r.output.get("items", []), 1):
            if item.get("reasoning_ref"):
                refs[f"{sid}-{n}"] = item["reasoning_ref"]
    return refs


def _search_record(steps: dict[str, StepResult], given) -> dict:
    """Every search and tool call, with its query, filters and result count; repeats are numbered (§5.4)."""
    searches = []
    for r in steps.values():
        if r.call not in TOOL_CALLS or r.status == "skipped":
            continue
        for n, out in enumerate(r.earlier + [r.output or {}]):
            rec = (out or {}).get("search_record")
            for entry in rec if isinstance(rec, list) else [rec] if rec else []:
                searches.append({k: v for k, v in entry.items() if k in ("tool", "query", "filters", "results", "allowed", "pages",
                                                                          "dropped_by_page_check", "dropped", "note")}
                                | ({"repeat": n} if n else {}))
    record = {"searches": searches}
    if isinstance(given, dict) and given.get("note"):
        record["note"] = given["note"]
    return record


# --- A7 common checks ---------------------------------------------------------------------------------------------------
def _source_text(src: dict, r: ReplyInputs, services: Services, texts: dict) -> str | None:
    """The text a result's source quotes: an evidence part, a search hit, a stored snapshot or a stored page."""
    kind, ref = src.get("kind"), src.get("ref", "")
    if kind in ("live_record", "public_page"):
        doc_ref, _, part = ref.partition("#")
        for step in r.steps.values():
            out = step.output or {}
            if kind == "live_record" and out.get("snapshot_key") and out.get("record"):
                rec = out["record"]
                if f"{rec['system']}:{rec['entity_id']}" == doc_ref:
                    stored = r.ctx.get(out["snapshot_key"], "reply_check")  # read snapshots: the reply check only (D20)
                    rec = stored.get("record", stored)
                    return rec.get(part) if part in ("title", "status") else _flat(rec.get("fields", {}).get(part))
            for page in out.get("pages", []) if kind == "public_page" else []:
                if page["url"] == doc_ref:
                    stored = r.ctx.get(page["page_key"], "reply_check")
                    return next((b["text"] for b in stored["blocks"] if b["block_id"] == part), None) if part else \
                        " ".join(b["text"] for b in stored["blocks"])
        return None
    return texts.get(src.get("source_id")) or texts.get(ref.rsplit("/", 1)[-1])


def _flat(v) -> str | None:
    return " ".join(map(str, v)) if isinstance(v, list) else None if v is None else str(v)


def _all_sources(r: ReplyInputs) -> dict[str, str]:
    found = [p.model_dump() for p in r.wc.evidence]
    for step in r.steps.values():
        for out in step.earlier + [step.output or {}]:
            for v in (out or {}).values():
                if isinstance(v, list):
                    found += [x for x in v if isinstance(x, dict)]
            found += [x for x in (step.input or {}).values() if isinstance(x, dict)]
            for v in (step.input or {}).values():
                if isinstance(v, list):
                    found += [x for x in v if isinstance(x, dict)]
    return source_texts(found)


def common_checks(draft: dict, r: ReplyInputs, services: Services) -> dict[str, tuple[bool, str]]:
    """The reply check's common checks (§2.7). Each gives (passed, why not)."""
    d, out = r.definition, {}
    model = RESULT_MODELS[d.reply_schema]
    try:
        model.model_validate(draft | ({"checks": None} if "checks" in model.model_fields else {}))
        out["schema_valid"] = (True, "")
    except ValidationError as e:
        out["schema_valid"] = (False, "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()[:3]))
        return out
    texts = _all_sources(r)
    bad = []
    for src in draft.get("sources", []):
        text = _source_text(src, r, services, texts)
        if text is None or not src.get("quote") or re.sub(r"\s+", " ", src["quote"]).strip() not in re.sub(r"\s+", " ", text):
            bad.append(src.get("source_id"))
    for res in draft.get("results", []):  # the Policy Agent's quotes: from the requirement and the policy
        if res.get("checked_by") == "agent":
            for quote, sid in ((res.get("requirement_quote"), res["req_id"]), (res.get("policy_quote"), res["policy_id"])):
                if not quote or quote not in (texts.get(sid) or ""):
                    bad.append(f"{res['req_id']}/{res['policy_id']}")
    out["quotes_verbatim"] = (not bad, f"not word for word in their source: {sorted(set(map(str, bad)))}")
    if "verdicts" in model.model_fields:
        need = r.evidence_ids()
        got = [v["part_id"] for v in draft.get("verdicts", [])]
        ok = sorted(got) == sorted(need) and len(set(got)) == len(got)
        out["verdicts_cover_evidence"] = (ok, f"verdicts for {got}, evidence parts {need}")
    out["enums_valid"] = (True, "")  # every verdict, result and status was checked against its enum by schema_valid
    rule_type = [p.policy_id for p in r.wc.policies if p.check.get("type") != "text"]
    have = {p["policy_id"] for p in draft.get("policy_results", [])}
    out["policies_covered"] = (set(rule_type) <= have, f"rule-type policies without a result: {sorted(set(rule_type) - have)}")
    code = [x for s in r.steps.values() if s.op == "policy_rules" and s.output for x in s.output.get("results", [])]
    given = [{k: v for k, v in x.items() if v is not None} for x in draft.get("policy_results", [])]
    if "policy_results" in model.model_fields:
        out["rule_results_unchanged"] = (_same(given, code), "policy_results differ from the rule engine's")
    else:
        mine = [x for x in draft.get("results", []) if x.get("checked_by") == "code" and x.get("result") != "not_applicable"]
        out["rule_results_unchanged"] = (all(any(c["policy_id"] == x["policy_id"] and c.get("about") == x["req_id"] and
                                                 c["result"] == x["result"] for c in code) for x in mine),
                                         "a code result was changed")
    if "search_record" in model.model_fields:
        ran = {s.call for s in r.steps.values() if s.call in TOOL_CALLS and s.status != "skipped"}
        logged = {e["tool"] for e in draft.get("search_record", {}).get("searches", [])}
        missing = ran - logged
        empty = draft.get("status") == "not_found" and not logged
        out["search_record_present"] = (not missing and not empty, f"calls missing from search_record: {sorted(missing)}")
    structured = [s for s in r.steps.values() if s.output and s.reasoning is not None]
    refs = draft["reasoning_refs"] if "reasoning_refs" in model.model_fields else _reasoning_refs(r.steps)
    unlinked = [s.step_id for s in structured if refs.get(s.step_id) != s.reasoning_ref or
                not services.objects.exists(s.reasoning_ref)]
    if structured and "verdicts" in model.model_fields:
        unlinked += [v["part_id"] for v in draft.get("verdicts", []) if not v.get("reasoning_steps")]
    for s in r.steps.values():  # a for_each model step: each item's reasoning
        for item in (s.output or {}).get("items", []):
            if item.get("reasoning_ref") and (item["reasoning_ref"] not in refs.values() or
                                              not services.objects.exists(item["reasoning_ref"])):
                unlinked.append(item["reasoning_ref"])
    out["reasoning_linked"] = (not unlinked, f"no stored reasoning for {unlinked}")
    reasoning_keys = set(refs.values())
    leaked = [s.get("source_id") for s in draft.get("sources", []) if "/reasoning/" in s.get("ref", "") or s.get("ref") in reasoning_keys]
    out["reasoning_not_evidence"] = (not leaked, f"sources that point to reasoning: {leaked}")
    return out


def _same(a: list[dict], b: list[dict]) -> bool:
    key = lambda x: json.dumps(x, sort_keys=True, default=str)  # noqa: E731
    return sorted(map(key, a)) == sorted(map(key, [{k: v for k, v in x.items() if v is not None} for x in b]))

