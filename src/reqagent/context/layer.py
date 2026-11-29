"""The context layer behind the orchestrator's ContextPort (context-layer-spec.md; plan Tasks 7.7-7.9).

- run (context.run): case loader, warm-up, prepare, extract items once per window, then organise topics and the task
  builder under the per-case organise lock (D8). Working memory keeps a row per finished window, so a run that stopped
  part-way resumes from the last finished window; a run that already finished returns the same dispatch.
- revise (context.revise, §7): the feedback becomes review_comment parts (checked by Guardrails); warm-up is skipped;
  the Brain reads only the feedback and the member parts of the topics in scope, and only those topics may change.
- update (context.update, plan GAP-008): approved records go to case memory and past data, which indexes them.
- agent_task: the agent_task bodies stay in case memory; the orchestrator fetches each one when it sends the task.
A failure is returned as context.failed with a reason code and a checkpoint (plan GAP-007). Every box gets a span
(`context.<box>`) and a step record. The layer runs as the service identity svc:context."""
from contextlib import contextmanager
from datetime import date, datetime, timezone
from types import SimpleNamespace
from typing import Any

from pydantic import TypeAdapter

from reqagent.context import case_loader, prepare, update, warm_up
from reqagent.context import schemas as s
from reqagent.context.extract_items import StepFailed, extract_window
from reqagent.context.organise_topics import organise
from reqagent.context.task_builder import build_tasks
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed
from reqagent.observability import tracing
from reqagent.stores import records
from reqagent.stores.case_memory import CaseMemory
from reqagent.stores.past_data import PastData
from reqagent.stores.working_memory import WorkingMemory

# ponytail: the identity is declared, not yet enforced; the identity service and permission check are plan tasks 4.2-4.3
SERVICE_IDENTITY = {"id": "svc:context", "roles": ["case_reader", "case_writer", "past_data_reader", "policy_reader",
                                                   "model_user", "safety_check_user"]}
JSON = TypeAdapter(Any)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ContextLayer:
    def __init__(self, *, pool, objects, config, policies, gateway, embedder, check_content=None, clock=_now):
        names = ()
        if check_content is None:
            from reqagent.guardrails.service import Guardrails

            guardrails = Guardrails(None, config=config)  # content checks need no token vault
            check_content, names = guardrails.check_content, guardrails.directory
        self.pool, self.objects, self.config, self.policies, self.gateway = pool, objects, config, policies, gateway
        self.check_content, self.names, self.clock = check_content, names, clock
        self.memory, self.working, self.past = CaseMemory(pool, embedder), WorkingMemory(pool), PastData(pool, embedder)

    # --- the port ----------------------------------------------------------------------------------
    def run(self, cmd: m.ContextRun) -> m.ContextCompleted | m.ContextFailed:
        return self._safely(cmd, self._run)

    def revise(self, cmd: m.ContextRevise) -> m.ContextCompleted | m.ContextFailed:
        return self._safely(cmd, self._revise)

    def update(self, cmd: m.ContextUpdate) -> m.ContextUpdated | m.ContextFailed:
        return self._safely(cmd, self._update)

    def agent_task(self, case_id: str, task_id: str) -> m.AgentTask:
        return self.memory.get_task(case_id, task_id)

    # --- failures, spans and step records ----------------------------------------------------------------
    def _safely(self, cmd, fn):
        progress = {"after": "start", "next": "case_loader"}
        try:
            return fn(cmd, progress)
        except Exception as e:  # noqa: BLE001 - every failure becomes context.failed; a crash (BaseException) is not caught
            reason = e.reason if isinstance(e, (StepFailed, ModelCallFailed)) else ReasonCode.internal_error
            detail = e.detail if isinstance(e, (StepFailed, ModelCallFailed)) else f"{type(e).__name__}: {e}"
            return m.ContextFailed(event="context.failed", run_id=cmd.run_id, case_id=cmd.case_id, reason=reason, detail=detail[:500],
                                   checkpoint=m.Checkpoint(key=f"working_memory/{cmd.run_id}", after_step=progress["after"],
                                                           next_step=getattr(e, "step", progress["next"])),
                                   failed_at=self.clock())

    @contextmanager
    def _box(self, name: str, cmd, progress: dict, *, step: str | None = None, input_=None):
        step = step or name
        progress["next"] = step
        rec = SimpleNamespace(output=None, checks=None, reasoning=None, count=None)
        round_ = getattr(cmd, "round", 1)
        failure = None
        with tracing.span(f"context.{name}", case_id=cmd.case_id, run_id=cmd.run_id, round=round_) as span:
            try:
                yield rec
            except Exception as e:  # noqa: BLE001 - every failure leaves a failed step record; a crash (BaseException) does not
                span.fail(getattr(e, "reason", ReasonCode.internal_error))
                failure = e
            span.set(count=rec.count)
        records.record_step(self.pool, cmd.case_id, cmd.run_id, round_, f"context.{name}", input_=JSON.dump_python(input_, mode="json"),
                            output=JSON.dump_python(rec.output, mode="json"),
                            checks={"errors": getattr(failure, "detail", f"{type(failure).__name__}: {failure}")} if failure else rec.checks,
                            reasoning=JSON.dump_python(rec.reasoning, mode="json") if rec.reasoning else None,
                            status="failed" if failure else "ok")
        if failure:
            raise failure
        progress["after"] = step

    @contextmanager
    def _organise_lock(self, case_id: str):
        """One run at a time per case for organise topics and the task builder (architecture-overview.md §4.6)."""
        key = f"organise:{case_id}"
        with self.pool.connection() as conn:
            conn.autocommit = True
            conn.execute("SELECT pg_advisory_lock(hashtext(%s))", (key,))
            try:
                yield
            finally:
                conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (key,))
                conn.autocommit = False

    # --- context.run ----------------------------------------------------------------------------------
    def _run(self, cmd: m.ContextRun, progress) -> m.ContextCompleted:
        case_id, run_id = cmd.case_id, cmd.run_id
        if done := self.memory.get_dispatch(case_id, run_id):
            return self._completed(cmd, done)
        with self._box("case_loader", cmd, progress, input_=cmd.event) as box:
            box.output = case_loader.load(cmd.event, objects=self.objects, memory=self.memory, release=self.config.release)
            box.count = box.output.parts_added
        with self._box("warm_up", cmd, progress, input_={"case_id": case_id}) as box:
            brief, box.output = warm_up.warm_up(case_id, memory=self.memory, past_data=self.past, config=self.config,
                                                policies=self.policies, today=date.today())
        if (plan := self.working.get_window_plan(run_id)) is None:
            with self._box("prepare", cmd, progress, input_={"case_id": case_id}) as box:
                parts = self.memory.get_parts(case_id)
                box.output = plan = prepare.prepare(case_id, parts, brief, self.config)
                box.count = plan.window_count
                box.checks = {"not_analysed_local_only": [p.part_id for p in parts if p.model_policy != "external_allowed"]}
                self.working.put_window_plan(run_id, plan)
                self.working.set_progress(run_id, case_id, "plan")
        items = self._extract(cmd, plan, brief, progress)
        record = self._organise_and_dispatch(cmd, brief, items, progress, first_run=not brief.history.previous_cases)
        return self._completed(cmd, record)

    def _extract(self, cmd, plan: s.WindowPlan, brief, progress, must_produce=()) -> list[s.PassOneItem]:
        parts = {p.part_id: p for p in self.memory.get_parts(cmd.case_id)}
        done = self.working.done_windows(cmd.run_id)
        taken = {i.item_id for i in self.memory.get_items(cmd.case_id) + self.working.get_items(cmd.run_id)}  # earlier rounds, windows
        self.working.set_progress(cmd.run_id, cmd.case_id, "pass_1")
        for w in plan.windows:
            step = f"extract_items:{w.window_id}"
            if w.window_id in done:  # finished before the run stopped: resume after it
                progress["after"] = step
                continue
            seen = set(w.part_ids) | set(w.context_part_ids or [])
            with self._box("extract_items", cmd, progress, step=step, input_={"window": w}) as box:
                out = extract_window(w, signals=[x for x in plan.signals if x.part_id in seen], parts=parts, brief=brief,
                                     config=self.config, gateway=self.gateway, case_id=cmd.case_id, run_id=cmd.run_id,
                                     must_produce=[p for p in must_produce if p in w.part_ids], taken_item_ids=taken)
                taken |= {i.item_id for i in out.items}
                self.working.put_items(cmd.run_id, w.window_id, out.items, len(out.dropped))
                box.output, box.reasoning, box.count = out.items, out.reasoning, len(out.items)
                box.checks = {"dropped": out.dropped, "changed": out.changed, "calls": out.calls}
        self.working.set_progress(cmd.run_id, cmd.case_id, "pass_1_checked")
        return self.working.get_items(cmd.run_id)

    def _organise_and_dispatch(self, cmd, brief, items, progress, *, first_run: bool, scope: set[str] | None = None,
                               new_topic: bool = False, no_action=()) -> s.DispatchRecord:
        case_id, run_id = cmd.case_id, cmd.run_id
        parts = {p.part_id: p for p in self.memory.get_parts(case_id)}
        with self._organise_lock(case_id):
            existing = self.memory.get_topics(case_id)
            case_items = self.memory.get_items(case_id)
            seeded = brief.seeded_topics + existing if scope is None else [t for t in existing if t.topic_id in scope]
            tasks = self.memory.get_tasks(case_id)
            dispatched = {t["need_id"]: t["task_id"] for t in tasks} | {q.question_id: None for q in self.memory.get_open_questions(case_id)}
            self.working.set_progress(run_id, case_id, "pass_2")
            with self._box("organise_topics", cmd, progress, input_={"items": [i.item_id for i in items]}) as box:
                org = organise(items, seeded=seeded, case_items=case_items, parts=parts, brief=brief, config=self.config,
                               gateway=self.gateway, case_id=case_id, run_id=run_id, scope=scope, new_topic=new_topic,
                               existing_need_ids=set(dispatched), taken_topic_ids={t.topic_id for t in existing})
                self.memory.put_topics(case_id, org.topics, items)
                box.output, box.count = org.topics, len(org.topics)
                box.reasoning = {t.topic_id: t.reasoning_steps for t in org.topics}
                box.checks = {"fixed": org.fixed, "noise_item_ids": org.noise_item_ids, "calls": org.calls}
            with self._box("task_builder", cmd, progress, input_={"topics": [t.topic_id for t in org.topics]}) as box:
                n = max(getattr(cmd, "round", 1), len(self.memory.dispatch_ids(case_id)) + 1)
                record, bodies, truncated = build_tasks(
                    case_id=case_id, topics=org.topics, items={i.item_id: i for i in case_items + items}, parts=parts, brief=brief,
                    config=self.config, policies=self.policies, dispatched=dispatched, dispatch_id=f"dsp-{case_id}-{n:02d}",
                    # the orchestrator's re-runs take task IDs too (architecture-overview.md §4.8); a revise lists them
                    taken_task_ids={t["task_id"] for t in tasks} | set(getattr(cmd, "task_ids_in_use", [])),
                    first_run=first_run, now=self.clock())
                if scope is not None:
                    record = record.model_copy(update={"no_action": list(no_action), "reopened_topics": sorted(
                        {t.topic_id for t in record.tasks} | {q.topic_id for q in record.open_questions})})
                self.memory.put_dispatch(case_id, run_id, record, bodies)
                box.output, box.count = record, len(record.tasks)
                box.checks = {"evidence_truncated": truncated}
        self.working.set_progress(run_id, case_id, "done")
        self.working.clear(run_id)
        return record

    def _completed(self, cmd, record: s.DispatchRecord) -> m.ContextCompleted:
        tasks = [m.DispatchTask(task_id=t.task_id, topic_id=t.topic_id, need_id=t.need_id, agent=t.agent, depends_on=t.depends_on,
                                status=t.status) for t in record.tasks]
        return m.ContextCompleted(
            event="context.completed", run_id=cmd.run_id, case_id=cmd.case_id,
            dispatch=m.Dispatch(dispatch_id=record.dispatch_id, first_run=bool(record.first_run), tasks=tasks,
                                open_question_ids=[q.question_id for q in record.open_questions],
                                summary={k: v for k, v in record.summary.items() if isinstance(v, int)}),
            agent_tasks=[self.memory.get_task(cmd.case_id, t.task_id) for t in record.tasks])

    # --- context.revise ---------------------------------------------------------------------------------
    def _revise(self, cmd: m.ContextRevise, progress) -> m.ContextCompleted:
        case_id, run_id = cmd.case_id, cmd.run_id
        if done := self.memory.get_dispatch(case_id, run_id):
            return self._completed(cmd, done)
        with self._box("case_loader", cmd, progress, input_={"feedback_ids": cmd.feedback_ids}) as box:
            box.output = case_loader.load_feedback(cmd, objects=self.objects, memory=self.memory, check_content=self.check_content,
                                                   names=self.names)
        brief = self.memory.get_brief(case_id).model_copy(update={"round": cmd.round})  # warm-up is skipped (§7.2)
        self.memory.put_brief(brief)
        scope = set(cmd.scope.topic_ids)
        if (plan := self.working.get_window_plan(run_id)) is None:
            with self._box("prepare", cmd, progress, input_={"scope": cmd.scope}) as box:
                items = {i.item_id: i for i in self.memory.get_items(case_id)}
                members = [p for t in self.memory.get_topics(case_id, list(scope)) for x in t.members if x.item_id in items
                           for p in items[x.item_id].part_ids]
                feedback = self.memory.get_parts(case_id, cmd.feedback_ids)
                box.output = plan = prepare.revision_plan(case_id, cmd.round, feedback, list(dict.fromkeys(members)))
                self.working.put_window_plan(run_id, plan)
        new_items = self._extract(cmd, plan, brief, progress, must_produce=cmd.feedback_ids)
        produced = {p for i in new_items for p in i.part_ids}
        no_action = [s.NoAction(feedback_id=f, reason="not_addressed") for f in cmd.feedback_ids if f not in produced]
        record = self._organise_and_dispatch(cmd, brief, new_items, progress, first_run=False, scope=scope,
                                             new_topic=cmd.scope.new_topic, no_action=no_action)
        return self._completed(cmd, record)

    # --- context.update ---------------------------------------------------------------------------------
    def _update(self, cmd: m.ContextUpdate, progress) -> m.ContextUpdated:
        progress["next"] = "update"
        with self._box("update", cmd, progress, input_={"review_id": cmd.review_id}) as box:
            approved = update.approved_records(cmd, objects=self.objects, memory=self.memory, now=self.clock())
            self.memory.write_approved(approved)
            for key in cmd.task_results:
                self.memory.put_result_ref(cmd.case_id, key.rsplit("/", 1)[-1].removesuffix(".json"), key)
            for r in approved.requirements:
                self.past.add_requirement(r)
            for d in approved.decisions:
                self.past.add_decision(d)
            for a in approved.answers:
                self.past.add_answer(a)
            for t in approved.terms:
                self.past.add_term(t)
            for q in approved.open_questions:
                self.past.add_open_question(q)
            box.output, box.count = approved, sum(len(x) for x in (approved.requirements, approved.decisions, approved.answers,
                                                                   approved.terms, approved.open_questions))
        return m.ContextUpdated(event="context.updated", run_id=cmd.run_id, case_id=cmd.case_id, review_id=cmd.review_id,
                                updated=["case_context", "past_data"], finished_at=self.clock())
