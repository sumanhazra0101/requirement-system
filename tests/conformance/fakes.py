"""Fake layers for the conformance tests. Each answers from the scenario and records every command it receives."""
import time
from datetime import datetime, timezone

from reqagent.core import ids
from reqagent.core import messages as m
from tests.conformance.scenario import ContextOutcome, Scenario, ScenarioTask

NOW = datetime(2026, 10, 15, 9, 0, tzinfo=timezone.utc)
REPLY_SCHEMA = {"live_system_verifier": "reqagent.agent.verdicts/1.0", "precedent": "reqagent.agent.verdicts/1.0",
                "external_research": "reqagent.agent.term_meaning/1.0"}


EVIDENCE_TEXT = "For us blocking is a must, logging is not enough."  # content: must never reach the orchestrator's tables


def agent_task(case_id: str, t: ScenarioTask, dispatch_id: str) -> m.AgentTask:
    return m.AgentTask(task_id=t.task_id, dispatch_id=dispatch_id, topic_id=t.topic_id, depends_on=t.depends_on,
                       need=t.need_id, agent=t.agent, inputs={"question": f"Check {t.task_id}."},
                       evidence=[m.EvidencePart(part_id="part_4be1c09d_e1_0042", role="evidence",
                                                llm_content=[{"type": "text", "text": EVIDENCE_TEXT}])],
                       policies=[], tools=["case.search"], budget={"max_evidence_parts": 4}, reply_schema=REPLY_SCHEMA[t.agent])


def _outputs(case: str, version) -> list[m.Output]:
    return [m.Output(kind=k, key=ids.output_key(case, k, version, "json"), content_sha256=f"{k}{version}" + "0" * 60,
                     renditions={"md": ids.output_key(case, k, version, "md"), "pdf": ids.output_key(case, k, version, "pdf")})
            for k in ("brd", "erd")]


class _Recorder:
    def __init__(self, layers):
        self._layers = layers

    def _got(self, cmd):
        self._layers.received.append(cmd)
        self._layers.received_at[id(cmd)] = datetime.now(timezone.utc)
        return self._layers.scenario


class FakeContext(_Recorder):
    """Keeps the agent_task bodies it built, as the context layer does in case memory."""

    def agent_task(self, case_id: str, task_id: str) -> m.AgentTask:
        return self._layers.bodies[task_id]

    def _completed(self, run_id, case_id, round_no):
        sc = self._layers.scenario
        scripted = sc.rounds[round_no - 1].context if round_no <= len(sc.rounds) else None
        out = scripted or ContextOutcome(tasks=[])  # a round the scenario doesn't script: no new tasks
        dispatch_id = f"dsp-{case_id}-{round_no:02d}"
        tasks = [m.DispatchTask(task_id=t.task_id, topic_id=t.topic_id, need_id=t.need_id, agent=t.agent,
                                depends_on=t.depends_on, status="waiting" if t.depends_on else "ready") for t in out.tasks]
        bodies = [agent_task(case_id, t, dispatch_id) for t in out.tasks]
        self._layers.bodies.update({b.task_id: b for b in bodies})
        return m.ContextCompleted(
            event="context.completed", run_id=run_id, case_id=case_id,
            dispatch=m.Dispatch(dispatch_id=dispatch_id, first_run=round_no == 1, tasks=tasks,
                                open_question_ids=out.open_question_ids,
                                summary={"tasks": len(tasks), "ready": sum(not t.depends_on for t in out.tasks)}),
            agent_tasks=bodies)

    def run(self, cmd):
        self._got(cmd)
        packages = self._layers.scenario.packages  # each package's run gets the tasks of the round it starts
        return self._completed(cmd.run_id, cmd.case_id, packages.index(cmd.event.package_id) + 1 if cmd.event.package_id in packages else 1)

    def revise(self, cmd):
        self._got(cmd)
        return self._completed(cmd.run_id, cmd.case_id, cmd.round)

    def update(self, cmd):
        self._got(cmd)
        return m.ContextUpdated(event="context.updated", run_id=cmd.run_id, case_id=cmd.case_id, review_id=cmd.review_id,
                                updated=["case_context", "past_data"], finished_at=NOW)


class FakeAgents(_Recorder):
    def run(self, cmd):
        sc = self._got(cmd)
        delay = self._layers.delays.get(cmd.task_id, 0)
        time.sleep(delay[min(cmd.attempt, len(delay)) - 1] if isinstance(delay, list) else delay)
        scripted = next((r.agents[cmd.task_id] for r in reversed(sc.rounds) if cmd.task_id in r.agents), "answered")
        per_attempt = scripted.split(",")  # e.g. "failed:tool_error,answered": fails once, then answers
        outcome = per_attempt[min(cmd.attempt, len(per_attempt)) - 1]
        status, _, reason = outcome.partition(":")
        failed = status == "failed"
        return m.AgentCompleted(event="agent.completed", run_id=cmd.run_id, case_id=cmd.case_id, task_id=cmd.task_id,
                                agent=cmd.agent, status=status, reason=(reason or None) if failed else None,
                                checkpoint=m.Checkpoint(key=ids.checkpoint_key(cmd.case_id, cmd.task_id, cmd.attempt, "S1"),
                                                        after_step="S1", next_step="S2") if failed else None,
                                reply_schema=None if failed else REPLY_SCHEMA.get(cmd.agent),
                                result_key=None if failed else ids.result_key(cmd.case_id, cmd.task_id),
                                usage=m.Usage(llm_calls=1), finished_at=NOW)


def provenance(case_id: str, version) -> dict:
    """The consolidation spec's own provenance index (K10), IDs only."""
    from reqagent.core.schema_registry import spec_examples

    spec = next(e.data for e in spec_examples(["consolidation-layer-spec.md"]) if "requirements" in e.data
                and isinstance(e.data.get("requirements"), dict) and "open_questions" in e.data)
    return spec | {"case_id": case_id, "version": version}


class FakeConsolidation(_Recorder):
    def provenance(self, case_id, key):
        return provenance(case_id, key)

    def _completed(self, case_id, run_id, version, final=False):
        return m.ConsolidationCompleted(event="consolidation.completed", run_id=run_id, case_id=case_id, final=final,
                                        outputs=_outputs(case_id, version), open_items=0,
                                        policy_flags=[m.PolicyFlag(req_id="FR-07", policy_id="POL-SEC-017",
                                                                   mark="does_not_match_policy")],
                                        provenance_key=ids.provenance_key(case_id, version),
                                        review_pack_key=ids.review_pack_key(case_id, version),
                                        usage={"llm_calls": 1}, finished_at=NOW)

    def _held_or_completed(self, case_id, run_id, round_no, after_hold: str | None = None):
        """The round's scripted holds, one per pass, then the completed version. Decided by the command alone (run:
        the first hold; resume of hold n: hold n+1), so a command sent again after a crash gets the same answer."""
        holds = self._layers.scenario.rounds[round_no - 1].holds if round_no <= len(self._layers.scenario.rounds) else []
        n = int(after_hold.rsplit("-", 1)[1]) + 1 if after_hold else 1
        if n <= len(holds):
            return m.ConsolidationHeld(event="consolidation.held", case_id=case_id, round=round_no,
                                       hold_id=f"hold-{case_id}-r{round_no}-{n:02d}", findings=holds[n - 1])
        return self._completed(case_id, run_id, round_no)

    def run(self, cmd):
        self._got(cmd)
        return self._held_or_completed(cmd.case_id, cmd.run_id, cmd.round)

    def resume(self, cmd):
        self._got(cmd)
        return self._held_or_completed(cmd.case_id, None, cmd.round, after_hold=cmd.hold_id)

    def finalize(self, cmd):
        self._got(cmd)
        return self._completed(cmd.case_id, None, "final", final=True)


class FakePublisher(_Recorder):
    def publish(self, cmd):
        sc = self._got(cmd)
        if sc.rounds[min(cmd.round, len(sc.rounds)) - 1].publish == "fail":
            return m.PublishFailed(event="publish.failed", case_id=cmd.case_id, round=cmd.round, mode=cmd.mode,
                                   reason="tool_unavailable", detail="repository did not respond", failed_at=NOW)
        status = {"draft": "draft", "approved": "approved", "closed": "closed_not_approved"}[cmd.mode]
        return m.PublishCompleted(
            event="publish.completed", case_id=cmd.case_id, round=cmd.round, mode=cmd.mode, failed=[], published_at=NOW,
            published=[m.Published(kind=d.kind, version=d.version if isinstance(d.version, int) else cmd.round, status=status,
                                   destination="document_repository",
                                   content_sha256=d.content_sha256 if cmd.mode != "approved" else "a" + d.content_sha256[1:],
                                   url=f"docrepo://{cmd.case_id}/{d.kind}/v{d.version}") for d in cmd.documents])


class FakeReviewChannel(_Recorder):
    """Also stands in for the review service, which keeps every decision with its comments."""

    def post_review(self, cmd):
        self._got(cmd)

    def decision(self, case_id, review_id):
        return self._layers.decisions[review_id]

    def post_plan(self, cmd):
        self._got(cmd)


class FakeGuardrailOwner(_Recorder):
    """Also stands in for where a hold decision is kept: with its comments and reasons, which the orchestrator never stores."""

    def post(self, cmd):
        self._got(cmd)

    def decision(self, case_id, hold_id):
        return self._layers.hold_decisions[hold_id]


class FakeArchive(_Recorder):
    def write(self, cmd):
        self._got(cmd)
        return m.ArchiveWritten(event="archive.written", case_id=cmd.case_id, final_status=cmd.final_status,
                                archive_key=ids.archive_key(cmd.case_id), written_at=NOW)


class FakeLayers:
    def __init__(self, scenario: Scenario):
        self.scenario = scenario
        self.received: list = []
        self.bodies: dict[str, m.AgentTask] = {}  # the context layer's copy of each agent_task
        self.delays: dict[str, float] = {}  # task_id -> seconds the fake agent takes
        self.received_at: dict[int, datetime] = {}
        self.decisions: dict[str, m.ReviewDecided] = {}  # review_id -> the decision, as the review service keeps it
        self.hold_decisions: dict[str, m.GuardrailReviewDecided] = {}  # hold_id -> the owner's decision
        self.context = FakeContext(self)
        self.agents = FakeAgents(self)
        self.consolidation = FakeConsolidation(self)
        self.publisher = FakePublisher(self)
        self.review_channel = FakeReviewChannel(self)
        self.guardrail_owner = FakeGuardrailOwner(self)
        self.archive = FakeArchive(self)

    def hold_decision(self, pending: dict) -> m.GuardrailReviewDecided:
        """The class owner's scripted decision on the hold that is open."""
        r = self.scenario.rounds[pending["round"] - 1]
        n = int(pending["hold_id"].rsplit("-", 1)[1])
        decided = m.GuardrailReviewDecided(event="guardrail.review.decided", case_id=self.scenario.case_id, hold_id=pending["hold_id"],
                                           decided_by="u-priv-1", role=pending["owner_role"],
                                           decisions=[m.FindingDecision(**x) for x in r.hold_decisions[n - 1]], decided_at=NOW)
        self.hold_decisions[pending["hold_id"]] = decided
        return decided

    def review_decision(self, round_no: int, review_id: str, run_id: str) -> m.ReviewDecided:
        r = self.scenario.rounds[round_no - 1].review
        decided = m.ReviewDecided(event="review.decided", run_id=run_id, case_id=self.scenario.case_id, review_id=review_id,
                                  round=round_no, decision=r.decision, decided_by="u-rev-1", role="requirement_owner",
                                  channel="inbox", feedback=r.feedback, close_reason=r.close_reason, decided_at=NOW)
        self.decisions[review_id] = decided
        return decided
