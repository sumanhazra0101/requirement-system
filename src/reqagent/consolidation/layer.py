"""The consolidation layer behind the orchestrator's ConsolidationPort (consolidation-layer-spec.md; plan Task 10.11).

- run (consolidation.run): intake, requirement drafter, rationale checks, feedback accounting (rounds 2+), critics,
  policy check, Guardrails check, then the document builder, provenance and review pack, and completion. In a revision
  round only the requirements touched by feedback or by re-run results are re-drafted (§5.1).
- On a stopping Guardrails class the round is held (consolidation.held); resume applies the owner's decisions, checks
  again, and goes on at the document builder (§4).
- finalize (consolidation.finalize): the closed version as it stands, with no model step (§6, D31).
Every box gets a span (`consolidation.<box>`, one per drafter topic call too) and a step record, and the round's state is
saved after it, so a run that stopped part-way resumes after the last finished box and a finished run returns the same
completion. A failure is consolidation.failed with a reason code and that checkpoint (§10). The layer runs as the service
identity svc:consolidation, with read-only configuration (D26); it writes only its case's outputs and work files."""
import json
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

from pydantic import TypeAdapter

from reqagent.consolidation import Failed, completion, critics, feedback_accounting, finalize, guardrails_check, hold, keys
from reqagent.consolidation import policy_check, provenance
from reqagent.consolidation import requirement_drafter as drafter
from reqagent.consolidation import schemas as s
from reqagent.consolidation.intake import intake as read_intake
from reqagent.consolidation.rationale_checks import check_round, fix_failures
from reqagent.consolidation.render import json_doc, markdown, pdf
from reqagent.consolidation.state import RoundState
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import FeedbackType, ReasonCode
from reqagent.observability import tracing
from reqagent.stores import records
from reqagent.stores.case_memory import CaseMemory

# ponytail: the identity is declared, not yet enforced; the identity service and permission check are plan tasks 4.2-4.3
SERVICE_IDENTITY = {"id": "svc:consolidation",  # §7; configuration is read only (D26)
                    "roles": ["consolidation_runner", "model_user", "safety_check_user", "agent_starter", "configuration_reader"]}
JSON = TypeAdapter(Any)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _number(topic_id: str) -> int:
    return int(re.sub(r"\D", "", topic_id) or 0)


class _NoEmbedder:
    """Case memory needs an embedder only to write parts, which this layer never does."""

    def embed(self, texts):
        raise RuntimeError("the consolidation layer does not write parts")


class ConsolidationLayer:
    def __init__(self, *, pool, objects, config, policies, gateway, check_policies, check_output=None, embedder=None, clock=_now):
        if check_output is None:
            from reqagent.guardrails.service import Guardrails

            check_output = Guardrails(None, config=config).check_output  # the output check needs no token vault
        self.pool, self.objects, self.config, self.policies, self.gateway = pool, objects, config, policies, gateway
        self.check_policies, self.check_output, self.clock = check_policies, check_output, clock
        self.memory = CaseMemory(pool, embedder or _NoEmbedder())

    # --- the port ------------------------------------------------------------------------------------------------
    def provenance(self, case_id: str, key: str) -> dict:
        """The provenance index of a version (K10): IDs only. The orchestrator routes review feedback with it."""
        index = s.Provenance.model_validate_json(self.objects.get(key))
        if index.case_id != case_id:
            raise ValueError(f"{key} is the provenance of {index.case_id}, not {case_id}")
        return index.model_dump(mode="json")

    def run(self, cmd: m.ConsolidationRun):
        return self._safely(cmd, lambda progress: self._run(cmd, progress))

    def resume(self, cmd: m.ConsolidationResume):
        return self._safely(cmd, lambda progress: self._resume(cmd, progress))

    def finalize(self, cmd: m.ConsolidationFinalize):
        return self._safely(cmd, lambda progress: finalize.finalize(cmd, objects=self.objects, check_output=self.check_output,
                                                                     box=lambda name, **kw: self._box(name, cmd, progress, **kw),
                                                                     clock=self.clock))

    # --- failures, the per-case lock, spans, step records, checkpoints ------------------------------------------------
    def _safely(self, cmd, fn):
        progress = {"after": "start", "next": "intake"}
        try:
            with self._lock(cmd.case_id):
                return fn(progress)
        except Exception as e:  # noqa: BLE001 - every failure becomes consolidation.failed; a crash (BaseException) is not caught
            reason, detail = (e.reason, e.detail) if isinstance(e, Failed) else (ReasonCode.internal_error, f"{type(e).__name__}: {e}")
            return m.ConsolidationFailed(event="consolidation.failed", case_id=cmd.case_id, round=cmd.round, reason=reason,
                                         detail=detail[:500], failed_at=self.clock(),
                                         checkpoint=m.Checkpoint(key=keys.checkpoint(cmd.case_id, cmd.round, "state"),
                                                                 after_step=progress["after"], next_step=progress["next"]))

    @contextmanager
    def _lock(self, case_id: str):
        """One consolidation at a time per case (architecture-overview.md §4.6)."""
        with self.pool.connection() as conn:
            conn.autocommit = True
            if not conn.execute("SELECT pg_try_advisory_lock(hashtext(%s))", (f"consolidation:{case_id}",)).fetchone()[0]:
                raise Failed(ReasonCode.internal_error, f"another consolidation is running for {case_id}")
            try:
                yield
            finally:
                conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (f"consolidation:{case_id}",))
                conn.autocommit = False

    @contextmanager
    def _box(self, name: str, cmd, progress: dict, *, state: RoundState | None = None, input_=None):
        progress["next"] = name
        if cmd.deadline and self.clock() > cmd.deadline:  # §8: the round's deadline, holds excluded
            raise Failed(ReasonCode.deadline_missed, f"the round's deadline passed before {name}")
        run_id = getattr(cmd, "run_id", None) or (state.command.run_id if state else None)
        rec, failure = SimpleNamespace(output=None, checks=None, count=None), None
        with tracing.span(f"consolidation.{name}", case_id=cmd.case_id, run_id=run_id, round=cmd.round) as span:
            try:
                yield rec
            except Failed as e:
                span.fail(e.reason)
                failure = e
            span.set(count=rec.count)
        records.record_step(self.pool, cmd.case_id, run_id, cmd.round, f"consolidation.{name}", input_=JSON.dump_python(input_, mode="json"),
                            output=JSON.dump_python(rec.output, mode="json", by_alias=True),
                            checks={"error": failure.detail} if failure else JSON.dump_python(rec.checks, mode="json"),
                            status="failed" if failure else "ok")
        if failure:
            raise failure
        progress["after"] = name
        if state is not None:
            state.done.append(name)
            self._save(state, "state")

    def _save(self, state: RoundState, name: str) -> None:
        c = state.command
        self.objects.put(keys.checkpoint(c.case_id, c.round, name), state.model_dump_json(by_alias=True).encode(), write_once=False)

    def _load(self, case_id: str, round_: int, name: str) -> RoundState | None:
        key = keys.checkpoint(case_id, round_, name)
        return RoundState.model_validate_json(self.objects.get(key)) if self.objects.exists(key) else None

    def _put(self, key: str, data) -> None:
        body = data if isinstance(data, bytes) else (data.encode() if isinstance(data, str) else
                                                    json.dumps(JSON.dump_python(data, mode="json", by_alias=True), indent=2,
                                                               ensure_ascii=False).encode())
        self.objects.put(key, body, write_once=False)

    # --- consolidation.run --------------------------------------------------------------------------------------------
    def _run(self, cmd: m.ConsolidationRun, progress):
        case_id, round_ = cmd.case_id, cmd.round
        done_key = keys.checkpoint(case_id, round_, "completion")
        if self.objects.exists(done_key):  # already finished: the same answer (a retried command)
            return m.ConsolidationCompleted.model_validate_json(self.objects.get(done_key))
        state = self._load(case_id, round_, "state")
        if state is None or state.command.run_id != cmd.run_id:
            state = RoundState(command=cmd)
        if state.pending:  # held and not yet decided: the same hold
            return hold.held(case_id, round_, state.holds, state.pending)
        intake, src = self._intake(state, progress)
        if "requirement_drafter" not in state.done:
            with self._box("requirement_drafter", cmd, progress, state=state, input_={"round": round_}) as rec:
                state.inputs = self._inputs(intake, src) if round_ == 1 else self._revision_inputs(intake, src, cmd.tasks)
                d = drafter.draft_round(intake, src, config=self.config, gateway=self.gateway, objects=self.objects, run_id=cmd.run_id,
                                        previous_provenance=src.previous_provenance, inputs=state.inputs)
                if round_ > 1 and (more := self._amended(intake, src, d, state.inputs)):
                    again = drafter.draft_round(intake, src, config=self.config, gateway=self.gateway, objects=self.objects,
                                                run_id=cmd.run_id, previous_provenance=src.previous_provenance, inputs=more)
                    redone = {r.req_id for r in again.requirements}
                    d.outputs = {tid: out.model_copy(update={"requirements": [r for r in out.requirements if r.req_id not in redone]})
                                 for tid, out in d.outputs.items()} | again.outputs
                    d.not_drafted = sorted(set(d.not_drafted) | {t for t in again.not_drafted if t not in d.outputs}, key=_number)
                    d.calls += again.calls
                    state.inputs |= more
                state.drafted, state.not_drafted, state.calls["draft"] = d.outputs, d.not_drafted, state.calls["draft"] + d.calls
                rec.output, rec.count = d.outputs, len(d.requirements)
        if "rationale_checks" not in state.done:
            with self._box("rationale_checks", cmd, progress, state=state) as rec:
                self._check(state, intake, src)
                rec.output, rec.count = state.checks, len(state.checks.unverified)
        if "feedback_accounting" not in state.done:
            with self._box("feedback_accounting", cmd, progress, state=state, input_={"feedback_ids": cmd.feedback_ids}) as rec:
                changed = [r for r in state.requirements if r.req_id in state.changed]
                state.accounting = feedback_accounting.account(intake.feedback, cmd.feedback_ids, changed, cmd.tasks,
                                                               previous_provenance=src.previous_provenance)
                rec.output = state.accounting
        if "critics" not in state.done:
            with self._box("critics", cmd, progress, state=state) as rec:
                report, calls, state.rules_only = critics.critique(state.requirements, intake, gateway=self.gateway, config=self.config,
                                                                   objects=self.objects, run_id=cmd.run_id, changed=set(state.changed))
                state.requirements, state.fixes, fix_calls = critics.fix_pass(
                    report, state.requirements, redraft=self._redraft(intake, src, state, "fix"),
                    check=lambda r: fix_failures(r, intake, src, policies=self.policies), changed=set(state.changed))
                state.critics, state.calls["critic"] = report, state.calls["critic"] + calls
                self._put(ids.draft_requirements_key(case_id, round_), {"case_id": case_id, "round": round_, "requirements": state.requirements})
                rec.output, rec.checks = report, state.fixes
        if "policy_check" not in state.done:
            with self._box("policy_check", cmd, progress, state=state) as rec:
                state.policy, state.policy_usage = self._policies(state.requirements, intake)
                rec.output = state.policy
        return self._guard_and_publish(state, intake, src, cmd, progress)

    def _intake(self, state: RoundState, progress):
        cmd = state.command
        with self._box("intake", cmd, progress, input_=cmd) as rec:
            intake, src = read_intake(cmd, memory=self.memory, objects=self.objects)
            src.previous_provenance = (json.loads(self.objects.get(ids.provenance_key(cmd.case_id, cmd.round - 1)))
                                       if src.previous else None)
            rec.output, rec.count = intake, len(intake.topics)
        return intake, src

    def _inputs(self, intake: s.Intake, src) -> dict[str, s.DraftInput]:
        return {t.topic_id: drafter.draft_input(t, intake, src, self.config) for t in intake.topics if t.task_results}

    def _revision_inputs(self, intake: s.Intake, src, tasks: list[m.TaskRef]) -> dict[str, s.DraftInput]:
        """§5.1: which topics are re-drafted, with which feedback as decisions and which earlier requirements. An answer
        drafts the question's topic with every earlier requirement, which it may amend (see `_amended`)."""
        before = {r["req_id"]: s.Requirement.model_validate(r) for r in src.previous_draft}
        prov = src.previous_provenance or {"requirements": {}, "open_questions": {}}
        want: dict[str, dict] = {}

        def add(topic_id, reqs=(), decision=None):
            w = want.setdefault(topic_id, {"previous": {}, "decisions": []})
            w["previous"] |= {r.req_id: r for r in reqs}
            if decision and decision not in w["decisions"]:
                w["decisions"].append(decision)

        for f in intake.feedback:
            decision = s.Decision(feedback_id=f.feedback_id, type=f.type, comment=f.comment, decided_by_role=src.feedback_role)
            rid, qid = f.about.get("req_id"), f.about.get("question_id")
            if f.type in (FeedbackType.edit, FeedbackType.missing_or_wrong, FeedbackType.add) and rid in before:
                add(before[rid].topic_ids[0], [before[rid]], decision)
            elif f.type == FeedbackType.answer and qid in prov["open_questions"]:
                add(prov["open_questions"][qid]["topic_ids"][0], before.values(), decision)
        known = {t for p in prov["requirements"].values() for t in p["task_ids"]}
        for t in tasks:
            if t.rerun_of:
                for rid, p in prov["requirements"].items():
                    if t.rerun_of in p["task_ids"] and rid in before:
                        add(before[rid].topic_ids[0], [before[rid]])
            elif t.task_id not in known:  # a new task from a scoped context run
                topic = next((x.topic_id for x in intake.topics if t.task_id in x.task_results), None)
                if topic:
                    add(topic, [r for r in before.values() if topic in r.topic_ids])
        return self._topic_inputs(intake, src, want)

    def _amended(self, intake: s.Intake, src, drafted, inputs: dict[str, s.DraftInput]) -> dict[str, s.DraftInput]:
        """§5.1: the requirements of other topics an answer's topic amended. Each of their topics is drafted again with the
        answer as a decision (and its own decisions), so the amendment cites the sources that topic rests on; a drafter
        can't re-cite sources it wasn't given. Only those topics are drafted again."""
        before = {r["req_id"]: s.Requirement.model_validate(r) for r in src.previous_draft}
        want: dict[str, dict] = {}
        for tid, inp in inputs.items():
            answers = [d for d in inp.decisions if d.type == FeedbackType.answer]
            for r in drafted.outputs[tid].requirements if answers and tid in drafted.outputs else []:
                if tid not in r.topic_ids and r.req_id in before:
                    w = want.setdefault(before[r.req_id].topic_ids[0], {"previous": {}, "decisions": []})
                    w["previous"][r.req_id] = before[r.req_id]
                    w["decisions"] += [d for d in answers if d not in w["decisions"]]
        order = [f.feedback_id for f in intake.feedback]
        for tid, w in want.items():
            if tid in inputs:  # drafted already for its own feedback: once more, with everything
                w["previous"] = {p.req_id: before[p.req_id] for p in inputs[tid].previous if p.req_id in before} | w["previous"]
                w["decisions"] = sorted({d.feedback_id: d for d in [*inputs[tid].decisions, *w["decisions"]]}.values(),
                                        key=lambda d: order.index(d.feedback_id) if d.feedback_id in order else len(order))
        return self._topic_inputs(intake, src, want)

    def _topic_inputs(self, intake: s.Intake, src, want: dict[str, dict]) -> dict[str, s.DraftInput]:
        topics = {t.topic_id: t for t in intake.topics}
        return {tid: drafter.draft_input(topics[tid], intake, src, self.config, decisions=w["decisions"],
                                         previous=[s.Previous(req_id=r.req_id, version=intake.round - 1, statement=r.statement)
                                                   for r in w["previous"].values()],
                                         extra_policies=self._marked_policies(src, w["previous"]))
                for tid, w in sorted(want.items(), key=lambda kv: _number(kv[0])) if tid in topics}

    def _marked_policies(self, src, reqs: dict) -> list[m.TaskPolicy]:
        """Round 2+: the policies an earlier version of these requirements was checked against (§5.2 gives FR-07 POL-SEC-017)."""
        out = {}
        for r in (src.previous.get("brd") or {}).get("requirements", []):
            for p in r["checks"]["policies"] if r["req_id"] in reqs else []:
                pol = self.policies.get(p["policy_id"], p["version"])
                out[pol.policy_id] = m.TaskPolicy(policy_id=pol.policy_id, version=pol.version, kind=pol.kind, title=pol.title,
                                                  statement=pol.statement, check=pol.check.model_dump(exclude_none=True))
        return list(out.values())

    def _redraft(self, intake: s.Intake, src, state: RoundState, kind: str):
        topics = {t.topic_id: t for t in intake.topics}

        def again(topic_id: str, errors: list[str]) -> s.DraftOutput | None:
            current = [r for r in state.requirements + [r for d in state.drafted.values() for r in d.requirements] if topic_id in r.topic_ids]
            base = state.inputs.get(topic_id) or drafter.draft_input(topics[topic_id], intake, src, self.config)
            previous = {p.req_id: p for p in base.previous} | {r.req_id: s.Previous(req_id=r.req_id, version=intake.round, statement=r.statement)
                                                               for r in current}
            out, calls, _ = drafter.draft_topic(base.model_copy(update={"errors": errors, "previous": list(previous.values())}),
                                                gateway=self.gateway, config=self.config, case_id=intake.case_id,
                                                run_id=state.command.run_id)
            state.calls[kind] += calls
            return out
        return again

    def _check(self, state: RoundState, intake: s.Intake, src) -> None:
        checked = check_round(state.drafted, intake, src, policies=self.policies, redraft=self._redraft(intake, src, state, "rebuild"))
        drafted = {r.req_id for r in checked.requirements}
        removed = {f.about.get("req_id") for f in intake.feedback if f.type == FeedbackType.remove}
        kept = [s.Requirement.model_validate(r) for r in src.previous_draft if r["req_id"] not in drafted | removed]
        carried = [s.Unverified.model_validate(u) for u in (src.previous_pack or {}).get("unverified", [])
                   if u["req_id"] in {r.req_id for r in kept}]
        order = lambda r: (r.req_id.split("-")[0], int(r.req_id.split("-")[1]))  # noqa: E731
        state.requirements = sorted(kept + checked.requirements, key=order)
        state.changed = sorted(drafted)
        state.checks = checked.result.model_copy(update={"unverified": sorted(checked.result.unverified + carried, key=order)})
        state.not_drafted = sorted(set(state.not_drafted) | set(checked.dropped_topics), key=_number)

    def _policies(self, reqs: list[s.Requirement], intake: s.Intake):
        return policy_check.check(reqs, intake, check_policies=self.check_policies, config=self.config, clock=self.clock)

    # --- Guardrails check and hold ------------------------------------------------------------------------------------
    def _guard_and_publish(self, state: RoundState, intake, src, cmd, progress):
        with self._box("guardrails_check", cmd, progress) as rec:
            texts = self._texts(state, src)
            result = guardrails_check.check(texts, check_output=self.check_output, config=self.config, round_=cmd.round,
                                            allowed=state.allowed)
            state.guardrails_calls += 1
            stopping = []
            for f in result.stopping_findings:
                if state.fixes_by_finding.get(hold.key(f), 0) >= hold.REPEATS:  # back after fix twice: to the review, marked
                    if not any(hold.same(f, x) for x in state.marked):
                        state.marked.append(f)
                else:
                    stopping.append(f)
            rec.output, rec.count = result, len(stopping)
        if stopping:
            state.holds, state.pending, state.held_at = state.holds + 1, stopping, self.clock()
            self._save(state, "state")
            self._save(state, "guardrails_check")  # the spec's checkpoint_key (§4)
            return hold.held(cmd.case_id, cmd.round, state.holds, stopping)
        self._save(state, "state")
        return self._publish(state, intake, src, cmd, progress)

    @staticmethod
    def _texts(state: RoundState, src) -> list:
        pack_texts = [(n.finding_id, n.note) for n in provenance.critic_notes(state)] + \
                     [(f"{f.req_id}:{f.policy_id}", f.reason) for f in state.policy.policy_flags if f.reason]
        return guardrails_check.texts(state.requirements, questions=[(q.question_id, q.triggered_by.quote) for q in src.questions],
                                      notes=pack_texts)

    def _resume(self, cmd: m.ConsolidationResume, progress):
        state = self._load(cmd.case_id, cmd.round, "guardrails_check")
        if state is None or not state.pending or hold.hold_id(cmd.case_id, cmd.round, state.holds) != cmd.hold_id:
            raise Failed(ReasonCode.internal_error, f"{cmd.hold_id} is not the open hold of round {cmd.round}")
        decided = {d.finding_id: d for d in cmd.decisions}
        if missing := [f.finding_id for f in state.pending if f.finding_id not in decided]:
            raise Failed(ReasonCode.internal_error, f"no decision for {', '.join(missing)}")
        if state.command.deadline and state.held_at:  # §8: the round's deadline excludes the time held
            state.command = state.command.model_copy(update={"deadline": state.command.deadline + (self.clock() - state.held_at)})
        state.held_at = None
        intake, src = self._intake(state, progress)
        with self._box("hold", cmd, progress, input_=cmd) as rec:
            checked = self._texts(state, src)
            for f in state.pending:
                d = decided[f.finding_id]
                if d.decision == "allow":
                    state.allowed.append(guardrails_check.allow(f, checked, reason=d.reason))
                else:
                    state.fixes_by_finding[hold.key(f)] = state.fixes_by_finding.get(hold.key(f), 0) + 1
                    self._fix(state, intake, src, f, d.comment)
            state.pending = []
            rec.output = {"allowed": len(state.allowed), "fixes": dict(state.fixes_by_finding)}
        return self._guard_and_publish(state, intake, src, state.command, progress)

    def _fix(self, state: RoundState, intake, src, finding: m.Finding, comment: str) -> None:
        """K8 fix: the drafter re-drafts that requirement with the owner's comment; then its rationale checks, the critics'
        rule checks and the policy check run again on it alone (the Guardrails check follows on the whole draft)."""
        old = next((r for r in state.requirements if r.req_id == finding.req_id), None)
        if old is None:  # a finding in a review-pack text (an open question's words) can't be re-drafted
            state.marked.append(finding)
            return
        topic = old.topic_ids[0]
        note = f"Owner's instruction for {old.req_id} ({finding.class_} in {finding.location.get('field')}): {comment}"
        out = self._redraft(intake, src, state, "hold_fix")(topic, [note])
        new = next((r for r in (out.requirements if out else []) if r.req_id == old.req_id), None)
        if new is None:
            return  # nothing came back: the finding will be found again
        checked = check_round({topic: s.DraftOutput(requirements=[new])}, intake, src, policies=self.policies, redraft=lambda t, e: None)
        if not checked.requirements:
            return
        new = checked.requirements[0]
        state.requirements = [new if r.req_id == old.req_id else r for r in state.requirements]
        state.checks = state.checks.model_copy(update={"unverified": [u for u in state.checks.unverified if u.req_id != new.req_id]
                                                       + checked.result.unverified})
        if state.critics and state.fixes:
            gone = {f.finding_id for f in state.critics.rule_findings + state.critics.model_findings if f.req_id == new.req_id}
            start = len(state.critics.rule_findings) + len(state.critics.model_findings)
            added = [f.model_copy(update={"finding_id": f"cr-r{intake.round}-{start + n:02d}"})
                     for n, f in enumerate(critics.rule_findings([new], intake, self.config), start=1) if f.req_id == new.req_id]
            state.critics = state.critics.model_copy(update={
                "rule_findings": [f for f in state.critics.rule_findings if f.finding_id not in gone] + added,
                "model_findings": [f for f in state.critics.model_findings if f.finding_id not in gone]})
            state.fixes = state.fixes.model_copy(update={"critic_notes": sorted([n for n in state.fixes.critic_notes if n not in gone] +
                                                                                [f.finding_id for f in added])})
        state.rules_only = sorted(set(state.rules_only) | {new.req_id})
        policy, usage = self._policies([new], intake)
        state.policy = s.PolicyCheckOutput(results=[x for x in state.policy.results if x.req_id != new.req_id] + policy.results,
                                           policy_flags=[x for x in state.policy.policy_flags if x.req_id != new.req_id] + policy.policy_flags)
        for k, v in usage.items():
            if isinstance(v, int) and not isinstance(v, bool):
                state.policy_usage[k] = state.policy_usage.get(k, 0) + v

    # --- documents, provenance, review pack, completion ---------------------------------------------------------------
    def _publish(self, state: RoundState, intake, src, cmd, progress):
        case_id, version = cmd.case_id, cmd.round
        with self._box("document_builder", cmd, progress, input_={"version": version}) as rec:
            docs = {k: json_doc.build(k, state, intake, src, policies=self.policies, version=version, generated_at=self.clock())
                    for k in ("brd", "erd")}
            for k, doc in docs.items():
                md = markdown.render(doc)
                self._put(ids.output_key(case_id, k, version, "json"), doc)
                self._put(ids.output_key(case_id, k, version, "md"), md)
                self._put(ids.output_key(case_id, k, version, "pdf"), pdf.render(md, doc))
            rec.output = {k: d["content_sha256"] for k, d in docs.items()}
        with self._box("provenance", cmd, progress, input_={"version": version}) as rec:
            self._put(ids.provenance_key(case_id, version), provenance.provenance(state.requirements, intake, src, version=version))
            pack = provenance.review_pack(state, intake, src, docs["brd"], version=version)
            self._put(ids.review_pack_key(case_id, version), pack)
            rec.output = {"requirements": len(pack.requirements), "open_questions": len(pack.open_questions)}
        with self._box("completion", cmd, progress) as rec:
            event = completion.completed(case_id=case_id, run_id=state.command.run_id, version=version, docs=docs,
                                         open_items=len(src.questions) + len(state.checks.unverified), policy_flags=state.policy.policy_flags,
                                         usage=completion.usage(state), finished_at=self.clock())
            self._put(keys.checkpoint(case_id, version, "completion"), event.model_dump_json(by_alias=True))
            rec.output = event
        return event
