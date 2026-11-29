"""A fake system and one seeded case (RC-2026-0142 waiting for review), for the API tests and the UI smoke test.
The records go through reqagent.stores.records, as the orchestrator writes them; the files sit in an in-memory store."""
import json
from types import SimpleNamespace

from reqagent.core import ids
from reqagent.stores import records as rec

CASE = "RC-2026-0142"
RUN = ids.run_id(CASE, 1)
REVIEW = f"rev-{CASE}-r1"
TASKS = {"live_system_verifier": ids.task_id(CASE, "live_system_verifier", 1),
         "external_research": ids.task_id(CASE, "external_research", 1),
         "precedent": ids.task_id(CASE, "precedent", 1)}
SECRET_TEXT = "Acme wants SSO for 4,000 seats"  # stands in for document content: must never reach a log or the stream
BRD_MD = f"# Business requirements: {CASE}\n\n## Requirements\n\n| ID | Requirement |\n| --- | --- |\n| BR-1 | {SECRET_TEXT} |\n"
PENDING = {"kind": "review", "case_id": CASE, "review_id": REVIEW, "run_id": RUN, "round": 1,
           "reviewer_role": "requirement_owner", "choices": ["approved", "rejected", "closed"], "channels": ["inbox"]}


class Jaeger:
    """A few spans of the case's trace, as JaegerRead.trace returns them."""
    def trace(self, trace_id):
        def span(i, name, parent, start_ms, ms, **attrs):
            return {"span_id": f"s{i}", "parent_id": parent, "trace_id": "t", "name": name, "start_ns": (1_000 + start_ms) * 1_000_000,
                    "end_ns": (1_000 + start_ms + ms) * 1_000_000, "attributes": {"case_id": CASE, "status": "ok", **attrs}}
        return [span(1, "orchestrator.dispatch_check", None, 0, 250), span(2, "ingestion.gateway", "s1", 10, 40),
                span(3, "context.case_loader", "s1", 60, 80, run_id=RUN), span(4, "agent.precedent", "s1", 150, 60, task_id=TASKS["precedent"]),
                span(5, "service.model_gateway", "s4", 160, 30, tokens_in=1200, tokens_out=300, model="gemini/gemini-3.5-flash-lite"),
                span(6, "agent.external_research", "s1", 150, 90, status="failed", reason_code="tool_unavailable")]


class Objects:
    def __init__(self):
        self.data: dict[str, bytes] = {}

    def put(self, key, data, **_):
        self.data[key] = data

    def exists(self, key):
        return key in self.data

    def get(self, key):
        return self.data[key]

    def list(self, prefix):
        return sorted(k for k in self.data if k.startswith(prefix))


class Runner:
    BEFORE = {"context_run": "intake", "publish_final": None}  # the steps a failed case can be resumed from (orchestrator)

    def __init__(self, pending=None):
        self._pending = pending
        self.submitted, self.resumed, self.states = [], [], {}

    def state(self, case_id):
        return self.states.get(case_id, {})

    def resume_failed(self, case_id, *, by):
        self.resumed.append((case_id, by))

    def pending(self, case_id):
        return self._pending if self._pending and self._pending["case_id"] == case_id else None

    def submit(self, envelope):
        self.submitted.append(envelope)


class Review:
    def __init__(self):
        self.calls = []

    def decide(self, review_id, *, by, decision, feedback=(), confirm_plan=False, close_reason=None):
        if by == "u-sub-1":
            raise PermissionError("the submitter cannot decide their own case")
        self.calls.append({"review_id": review_id, "by": by, "decision": decision, "close_reason": close_reason,
                           "feedback": list(feedback), "confirm_plan": confirm_plan})

    def preview_plan(self, review_id, feedback):
        from reqagent.core import messages as m
        if not feedback:
            raise ValueError("a rejection needs typed feedback")
        self.calls.append({"preview": review_id, "feedback": list(feedback)})
        return m.RevisionPlan(command="revision.plan", revision_id=f"rvp-{CASE}-r2", case_id=CASE, round=2, from_review_id=review_id,
                              actions=[m.RevisionAction(action_id="a1", action="consolidate_only", feedback_ids=["fb-r1-01"],
                                                        targets={"question_ids": ["Q-1"]})],
                              brain_started=False, reused={"task_ids": list(TASKS.values())},
                              then="consolidation.run, round 2, with all round 1 feedback", posted_to=[])


HOLD = f"hold-{CASE}-r1-01"
HOLD_FINDING = {"finding_id": "gr-r1-01", "class": "personal_data", "req_id": "BR-1", "location": {"field": "details", "chars": "112-138"}}


class Holds:
    """The hold owner service: one open request for the privacy owner."""
    def __init__(self):
        from reqagent.core import messages as m
        from reqagent.review.holds import HoldRequest
        self.calls = []
        request = m.GuardrailReviewRequest(command="guardrail.review.request", case_id=CASE, round=1, hold_id=HOLD, owner_role="privacy_owner",
                                           channels=[m.Channel(type="inbox", target="role:privacy_owner")], finding_ids=["gr-r1-01"],
                                           classes=["personal_data"])
        self.items = [HoldRequest(hold_id=HOLD, owner_role="privacy_owner", state="open", request=request, decision=None)]

    def requests(self, hold_id):
        return [r for r in self.items if r.hold_id == hold_id]

    def decide_hold(self, hold_id, by, decisions):
        from reqagent.core import messages as m
        if by != "u-priv-1":
            raise PermissionError(f"{by} does not own a class of {hold_id}")
        items = [m.FindingDecision.model_validate(d) for d in decisions]
        self.calls.append({"hold_id": hold_id, "by": by, "decisions": decisions})
        return m.GuardrailReviewDecided(event="guardrail.review.decided", case_id=CASE, hold_id=hold_id, decided_by=by, role="privacy_owner",
                                        decisions=items, decided_at="2026-11-29T10:05:00Z")


class Ingestion:
    def __init__(self):
        self.emit = lambda envelope: None
        self.received = []

    def ingest(self, submission, files):
        self.received.append((submission, files))
        self.emit({"case_id": "RC-2026-0200"})
        return SimpleNamespace(case_id="RC-2026-0200", package_id="pkg-2026-11-29-0001", status="accepted", rejections=[])


def system(pool, *, review=True):
    return SimpleNamespace(pool=pool, config=None, runner=Runner(PENDING), ingestion=Ingestion(),
                           review=Review() if review else None, holds=Holds() if review else None, objects=Objects())


def seed_hold(pool) -> None:
    """The case held in round 1 before it was resumed: consolidation.held names the finding's location, never its text."""
    _event(pool, "consolidation.held", {"event": "consolidation.held", "case_id": CASE, "round": 1, "hold_id": HOLD, "findings": [HOLD_FINDING]})


def _event(pool, type_, body, n=[0]):
    n[0] += 1
    env = {"schema": f"reqagent.test.{type_}/1.0", "message_id": f"msg-{n[0]:06d}-{type_}", "trace_id": "tr-4f1c2a9e",
           "case_id": CASE, "produced_by": "test", "produced_at": "2026-11-29T10:00:00Z", "body": body}
    rec.append_event(pool, CASE, env["message_id"], type_, env)


def seed(pool, objects, *, classification="internal") -> None:
    """The case after its first round, waiting for the reviewer."""
    rec.create_case(pool, CASE, "tr-4f1c2a9e")
    rec.record_step(pool, CASE, None, None, "ingestion.gateway", input_={"files": ["call.txt"]},
                    output={"package_id": "pkg-2026-10-15-0007", "header": {"classification": classification}}, status="ok")
    rec.record_step(pool, CASE, None, None, "ingestion.adapter.text", input_={}, output={"text": SECRET_TEXT}, status="ok")
    _event(pool, "package.ingested", {"event": "package.ingested", "case_id": CASE, "package_id": "pkg-2026-10-15-0007"})
    rec.add_run(pool, RUN, CASE, round_=1, started_by="package.ingested", package_id="pkg-2026-10-15-0007")
    _event(pool, "context.run", {"command": "context.run", "case_id": CASE, "run_id": RUN, "attempt": 1})
    rec.record_step(pool, CASE, RUN, 1, "context.case_loader", input_={}, output={"parts": 12}, status="ok")
    _event(pool, "context.completed", {"event": "context.completed", "case_id": CASE, "run_id": RUN})
    for agent, task in TASKS.items():
        rec.upsert_task(pool, task, RUN, CASE, agent=agent, depends_on=[], state="ready")
        rec.record_attempt(pool, task, 1)
        _event(pool, "agent.run", {"command": "agent.run", "case_id": CASE, "run_id": RUN, "task_id": task, "agent": agent, "attempt": 1})
    for agent, task in TASKS.items():
        if agent == "external_research":
            rec.record_failure(pool, CASE, RUN, task, step="agents", reason="tool_unavailable", detail="search down", checkpoint=None)
        else:
            rec.set_task_state(pool, task, "answered", result_key=ids.result_key(CASE, task))
        _event(pool, "agent.completed", {"event": "agent.completed", "case_id": CASE, "run_id": RUN, "task_id": task,
                                         "status": "failed" if agent == "external_research" else "answered",
                                         "usage": {"llm_calls": 2, "tool_calls": {"search": 1}}})
    rec.set_run_state(pool, RUN, "agents_running")
    rec.set_run_state(pool, RUN, "tasks_closed")
    rec.set_case_state(pool, CASE, "consolidating")
    _event(pool, "consolidation.run", {"command": "consolidation.run", "case_id": CASE, "run_id": RUN, "attempt": 1})
    outputs = [{"kind": k, "key": ids.output_key(CASE, k, 1, "json"),
                "renditions": {"md": ids.output_key(CASE, k, 1, "md"), "pdf": ids.output_key(CASE, k, 1, "pdf")}} for k in ids.DOC_KINDS]
    _event(pool, "consolidation.completed", {"event": "consolidation.completed", "case_id": CASE, "run_id": RUN, "outputs": outputs,
                                             "open_items": 1, "provenance_key": ids.provenance_key(CASE, 1),
                                             "review_pack_key": ids.review_pack_key(CASE, 1), "usage": {"llm_calls": 4}})
    for kind in ids.DOC_KINDS:
        objects.put(ids.output_key(CASE, kind, 1, "json"), json.dumps({"doc_id": ids.doc_id(kind, CASE), "requirements": [SECRET_TEXT]}).encode())
        objects.put(ids.output_key(CASE, kind, 1, "md"), BRD_MD.replace("Business", "Engineering" if kind == "erd" else "Business").encode())
        objects.put(ids.output_key(CASE, kind, 1, "pdf"), b"%PDF-1.4\n%fixture\n")
    objects.put(ids.review_pack_key(CASE, 1), json.dumps({"open_questions": [{"question_id": "Q-1", "text": SECRET_TEXT}]}).encode())
    objects.put(ids.provenance_key(CASE, 1), json.dumps({"BR-1": ["part_4be1c09d_e1_0047"]}).encode())
    rec.set_case_state(pool, CASE, "publishing_draft")
    _event(pool, "publish.request", {"command": "publish.request", "case_id": CASE, "round": 1, "mode": "draft", "attempt": 1})
    _event(pool, "publish.completed", {"event": "publish.completed", "case_id": CASE, "round": 1, "mode": "draft",
                                       "published": [{"kind": k, "version": 1, "status": "draft", "url": f"repo://{k}/v1"} for k in ids.DOC_KINDS],
                                       "failed": []})
    rec.set_case_state(pool, CASE, "awaiting_review")
    _event(pool, "review.request", {"command": "review.request", "case_id": CASE, "run_id": RUN, "review_id": REVIEW, "round": 1,
                                    "attempt": 1, "reviewer_role": "requirement_owner", "outputs": outputs,
                                    "review_pack_key": ids.review_pack_key(CASE, 1), "open_question_ids": ["Q-1"],
                                    "policy_flags": [], "failed_tasks": [{"task_id": TASKS["external_research"], "reason": "tool_unavailable"}],
                                    "rounds_left": 2, "choices": ["approved", "rejected", "closed"],
                                    "feedback_types": ["answer", "edit", "remove", "accept_flag", "recheck", "missing_or_wrong", "add"]})
