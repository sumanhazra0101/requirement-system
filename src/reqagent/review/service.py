"""The review service (plan Task 11.2; architecture-overview.md §4.2 steps 8-9, §4.8; B6, M8, M15, GAP-005, GAP-011).

It is the orchestrator's review channel port (post_review, decision, post_plan) and what the review screen calls (session,
pack, preview_plan, decide). preview_plan shows the reviewer the revision plan their feedback will trigger before they
confirm it (M15), built by the orchestrator's own rules (reqagent.orchestrator.revision.build_plan) from the provenance
of the version under review and the case's tasks, which the composition root passes in. It keeps every review with its one decision, the comments and the close reason; the orchestrator keeps
only the decision's IDs and type.

decide() checks the decision, stores it (the first decision from any channel counts), writes the review record to the
case store, and hands it to `on_decision`, which the composition root wires to the orchestrator's Runner.resume_with.
If the orchestrator refuses it, the review is open again. A newer review request for the case supersedes an open one
(a package arrived during review)."""
import json
from collections.abc import Callable
from datetime import datetime, timezone

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.config.loader import Person
from reqagent.core import messages as m
from reqagent.identity.permissions import Permissions
from reqagent.orchestrator.revision import build_plan
from reqagent.review.channels import Channels
from reqagent.review.schemas import ReviewSession, review_key

# What each feedback type is attached to (§4.8). `add` is something the draft does not have, so it may name a topic or nothing.
TARGETS = {"answer": {"question_id"}, "edit": {"req_id"}, "remove": {"req_id"}, "recheck": {"req_id"},
           "missing_or_wrong": {"req_id"}, "accept_flag": {"req_id", "policy_flag"}, "add": {"topic_id"}}


class ReviewClosed(RuntimeError):
    """The review is already decided, or superseded: the first decision counts."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def submitters(objects, case_id: str) -> list[str]:
    """Who submitted the case's packages, from each package manifest's header (M8: they may not decide)."""
    keys = [k for k in objects.list(f"s3://reqagent-packages/{case_id}/") if k.endswith("/manifest.json") and objects.meta(k)]
    return sorted({json.loads(objects.get(k))["header"]["submitted_by"] for k in keys})


class ReviewService:
    def __init__(self, pool, objects, *, people: dict[str, Person], channels: Channels,
                 on_decision: Callable[[m.ReviewDecided], None], clock=_now, config=None,
                 provenance: Callable[[str, str], dict] | None = None, case_tasks: Callable[[str], dict[str, str]] | None = None):
        """`provenance(case_id, key)`: the provenance index (the consolidation port's); `case_tasks(case_id)`: every task
        ID of the case -> its agent. Both, with `config`, only for preview_plan."""
        self.pool, self.objects, self.people, self.channels = pool, objects, people, channels
        self.on_decision, self.clock = on_decision, clock
        self.config, self.provenance, self.case_tasks = config, provenance, case_tasks
        self.permissions = Permissions(identity=None)  # only people's roles are checked here, not agents' grants

    # --- the orchestrator's port ------------------------------------------------------------------------
    def post_review(self, cmd: m.ReviewRequest) -> None:
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("UPDATE app.reviews SET state = 'superseded' WHERE case_id = %s AND state = 'open' AND review_id <> %s",
                         (cmd.case_id, cmd.review_id))
            new = conn.execute("INSERT INTO app.reviews (review_id, case_id, round, state, request) VALUES (%s,%s,%s,'open',%s) "
                               "ON CONFLICT (review_id) DO NOTHING RETURNING review_id",
                               (cmd.review_id, cmd.case_id, cmd.round, Jsonb(cmd.model_dump(mode="json")))).fetchone()
        if new:  # a repeated post is a retry: nobody is told twice
            for channel in cmd.channels:
                self.channels.send(channel, "review_request", cmd.case_id, cmd.review_id, self._links(cmd))

    def decision(self, case_id: str, review_id: str) -> m.ReviewDecided:
        row = self._row(review_id)
        if not row or row["case_id"] != case_id or row["state"] != "decided":
            raise LookupError(f"{review_id} of {case_id} has no decision")
        return m.ReviewDecided.model_validate(row["decision"])

    def post_plan(self, cmd: m.RevisionPlan) -> None:
        key = review_key(cmd.case_id, cmd.revision_id)
        if self.objects.meta(key):
            return  # posted already
        self.objects.put(key, cmd.model_dump_json().encode())
        for channel in cmd.posted_to:
            self.channels.send(channel, "revision_plan", cmd.case_id, cmd.revision_id, [f"/reviews/{cmd.from_review_id}"])

    # --- the review screen -----------------------------------------------------------------------------------
    def session(self, review_id: str) -> ReviewSession:
        row = self._row(review_id)
        if not row:
            raise LookupError(f"no review {review_id}")
        return ReviewSession(review_id=review_id, state=row["state"], request=row["request"], decision=row["decision"])

    def pack(self, review_id: str) -> dict:
        """The review pack consolidation wrote: rationales, open questions, policy marks, unverified requirements."""
        return json.loads(self.objects.get(self.session(review_id).request.review_pack_key))

    def preview_plan(self, review_id: str, feedback: list[dict]) -> m.RevisionPlan:
        """The revision plan a rejection with this feedback would trigger (§4.8 step 12), for the reviewer to confirm."""
        session = self.session(review_id)
        if session.state != "open":
            raise ReviewClosed(f"{review_id} is {session.state}")
        req = session.request
        items = self._items(feedback, req)
        if not items:
            raise ValueError("a rejection needs typed feedback: the revision plan is built from it (§4.8)")
        if not (self.config and self.provenance and self.case_tasks):
            raise NotImplementedError("the plan preview's inputs are not wired")
        # ponytail: the provenance key is named like the review pack's (core.ids); pass it in review.request if that changes
        key = req.review_pack_key.replace("/review_pack_", "/provenance_")
        return build_plan(case_id=req.case_id, round_=req.round + 1, review_id=review_id,
                          feedback=[f.model_dump(include={"feedback_id", "type", "about"}) for f in items],
                          provenance=self.provenance(req.case_id, key), tasks=self.case_tasks(req.case_id), config=self.config,
                          channels=self.config.channels["review"])

    def decide(self, review_id: str, by: str, decision: str, feedback: list[dict] = (), *, confirm_plan: bool = False,
               close_reason: str | None = None, channel: str = "inbox") -> m.ReviewDecided:
        session = self.session(review_id)
        if session.state != "open":
            raise ReviewClosed(f"{review_id} is {session.state}")
        req = session.request
        if decision not in req.choices:
            raise ValueError(f"{decision!r} is not offered in {review_id}")
        if channel not in {c.type for c in req.channels}:
            raise PermissionError(f"{channel!r} is not one of {review_id}'s channels")
        self._check_person(by, req)
        items = self._items(feedback, req)
        if decision == "rejected" and not confirm_plan:
            raise ValueError("the revision plan must be confirmed before it runs (M15)")
        key = review_key(req.case_id, review_id)
        decided = m.ReviewDecided(event="review.decided", run_id=req.run_id, case_id=req.case_id, review_id=review_id, round=req.round,
                                  decision=decision, decided_by=by, role=req.reviewer_role, channel=channel, feedback=items,
                                  feedback_key=key if items else None, close_reason=close_reason, decided_at=self.clock())
        with self.pool.connection() as conn:
            won = conn.execute("UPDATE app.reviews SET state = 'decided', decision = %s, decided_at = %s "
                               "WHERE review_id = %s AND state = 'open' RETURNING review_id",
                               (Jsonb(decided.model_dump(mode="json")), decided.decided_at, review_id)).fetchone()
        if not won:
            raise ReviewClosed(f"{review_id} was decided or superseded meanwhile")
        try:
            # ponytail: overwritable, because a decision the orchestrator refuses is taken back; the reviews table, not
            # the object, enforces one decision. Make it write-once when refusals are checked before storing.
            self.objects.put(key, decided.model_dump_json().encode(), write_once=False)
            self.on_decision(decided)
        except BaseException:
            with self.pool.connection() as conn:
                conn.execute("UPDATE app.reviews SET state = 'open', decision = NULL, decided_at = NULL WHERE review_id = %s", (review_id,))
            raise
        for c in req.channels:  # the other channels are told the request is closed
            if c.type != channel:
                self.channels.send(c, "review_closed", req.case_id, review_id, [f"/reviews/{review_id}"])
        if decision == "approved":  # the case's Slack channel hears it: a link to the approved documents, never their text
            for c in req.channels:
                if c.type == "slack":
                    self.channels.send(c, "approved", req.case_id, review_id, [f"/cases/{req.case_id}/documents"])
        return decided

    # --- checks ------------------------------------------------------------------------------------------------
    def _check_person(self, by: str, req: m.ReviewRequest) -> None:
        person = self.people.get(by)
        if person is None or req.reviewer_role not in person.roles:
            raise PermissionError(f"{by} does not hold {req.reviewer_role}")
        for submitter in submitters(self.objects, req.case_id) or [None]:  # M8: never the submitter of the case
            if not self.permissions.person_may(by, person.roles, "approve_case", req.case_id, author=submitter):
                raise PermissionError(f"{by} submitted {req.case_id}, so may not decide its review (M8)")

    def _items(self, feedback: list[dict], req: m.ReviewRequest) -> list[m.FeedbackItem]:
        """The feedback points, numbered in order (fb-r1-01, ...), each with a valid type and target."""
        items = [m.FeedbackItem.model_validate({"feedback_id": f"fb-r{req.round}-{n:02d}"} | dict(f)) for n, f in enumerate(feedback, 1)]
        self._check_targets(items, req)
        return items

    def _check_targets(self, items: list[m.FeedbackItem], req: m.ReviewRequest) -> None:
        if not items:
            return
        if not set(req.feedback_types) >= {f.type for f in items}:
            raise ValueError(f"feedback types offered are {req.feedback_types}")
        req_ids = {r["req_id"] for r in json.loads(self.objects.get(req.review_pack_key))["requirements"]}
        flags = {(f.req_id, f.policy_id) for f in req.policy_flags}
        for f in items:
            if not set(f.about) <= TARGETS[f.type] or (f.type != "add" and "req_id" not in f.about and "question_id" not in f.about):
                raise ValueError(f"{f.feedback_id}: {f.type} is attached to {sorted(TARGETS[f.type])}, not {sorted(f.about)}")
            if "req_id" in f.about and f.about["req_id"] not in req_ids:
                raise ValueError(f"{f.feedback_id}: no requirement {f.about['req_id']} in this review")
            if "question_id" in f.about and f.about["question_id"] not in req.open_question_ids:
                raise ValueError(f"{f.feedback_id}: no open question {f.about['question_id']} in this review")
            if f.type == "accept_flag" and not any(r == f.about["req_id"] and f.about.get("policy_flag", p) == p for r, p in flags):
                raise ValueError(f"{f.feedback_id}: {f.about['req_id']} has no such policy flag")

    def _row(self, review_id: str) -> dict | None:
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute("SELECT * FROM app.reviews WHERE review_id = %s", (review_id,)).fetchone()

    @staticmethod
    def _links(cmd: m.ReviewRequest) -> list[str]:
        return [f"/reviews/{cmd.review_id}"] + [p.url for p in cmd.published]
