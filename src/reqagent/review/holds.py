"""The Guardrails hold owner (architecture-overview.md §4.10 steps 7b-7c; plan Task 13.7, GAP-009, M8).

It is the orchestrator's GuardrailOwnerPort (post, decision) and what the hold screen calls (requests, decide_hold). The
orchestrator posts one request per owner role of the hold; each is kept and sent through that owner's channels as a
link. The owner decides every finding of their request once: `fix` with a comment or `allow` with a reason. The decision
is stored with its comments and reasons, written to the case store next to the review records, and handed to
`on_hold_decision`, which the composition root wires to Runner.resume_hold. If the orchestrator refuses it, the request
is open again. `decision()` returns every owner's decisions of the hold together, for consolidation.resume."""
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Literal

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.config.loader import Person
from reqagent.core import messages as m
from reqagent.core.envelope import Strict
from reqagent.review.channels import Channels
from reqagent.review.schemas import review_key
from reqagent.review.service import submitters


class HoldClosed(RuntimeError):
    """The owner's request is already decided: each finding is decided once."""


class HoldRequest(Strict):
    """One owner role's part of a hold, as the hold screen shows it."""
    hold_id: str
    owner_role: str
    state: Literal["open", "decided"]
    request: m.GuardrailReviewRequest
    decision: m.GuardrailReviewDecided | None


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HoldService:
    def __init__(self, pool, objects, *, people: dict[str, Person], channels: Channels,
                 on_hold_decision: Callable[[m.GuardrailReviewDecided], None], clock=_now):
        self.pool, self.objects, self.people, self.channels = pool, objects, people, channels
        self.on_hold_decision, self.clock = on_hold_decision, clock

    # --- the orchestrator's port ------------------------------------------------------------------------
    def post(self, cmd: m.GuardrailReviewRequest) -> None:
        with self.pool.connection() as conn:
            new = conn.execute("INSERT INTO app.holds (hold_id, owner_role, case_id, round, state, request) VALUES (%s,%s,%s,%s,'open',%s) "
                               "ON CONFLICT (hold_id, owner_role) DO NOTHING RETURNING hold_id",
                               (cmd.hold_id, cmd.owner_role, cmd.case_id, cmd.round, Jsonb(cmd.model_dump(mode="json")))).fetchone()
        if new:  # a repeated post is a retry: nobody is told twice
            for channel in cmd.channels:
                self.channels.send(channel, "hold", cmd.case_id, cmd.hold_id, [f"/holds/{cmd.hold_id}"])

    def decision(self, case_id: str, hold_id: str) -> m.GuardrailReviewDecided:
        """Every owner's decisions of the hold, once all of them have decided."""
        rows = [r for r in self.requests(hold_id) if r.request.case_id == case_id]
        if not rows or any(r.decision is None for r in rows):
            raise LookupError(f"{hold_id} of {case_id} is not decided by every owner")
        last = max((r.decision for r in rows), key=lambda d: d.decided_at)
        # ponytail: one record for a hold several owners decided names the last of them; each owner's own record is in
        # the case store (review_key) with who decided which finding.
        return last.model_copy(update={"decisions": [d for r in rows for d in r.decision.decisions]})

    # --- the hold screen -------------------------------------------------------------------------------------
    def requests(self, hold_id: str) -> list[HoldRequest]:
        with self.pool.connection() as conn:
            rows = conn.cursor(row_factory=dict_row).execute(
                "SELECT hold_id, owner_role, state, request, decision FROM app.holds WHERE hold_id = %s ORDER BY opened_at, owner_role",
                (hold_id,)).fetchall()
        return [HoldRequest.model_validate(r) for r in rows]

    def decide_hold(self, hold_id: str, by: str, decisions: list[dict]) -> m.GuardrailReviewDecided:
        person = self.people.get(by)
        mine = [r for r in self.requests(hold_id) if person and r.owner_role in person.roles]
        if not mine:
            raise PermissionError(f"{by} does not own a class of {hold_id}")
        open_ = [r for r in mine if r.state == "open"]
        if not open_:
            raise HoldClosed(f"{hold_id} was already decided by {mine[0].decision.decided_by}")
        req = open_[0].request
        if by in submitters(self.objects, req.case_id):
            raise PermissionError(f"{by} submitted {req.case_id}, so may not decide its hold (M8)")
        items = [m.FindingDecision.model_validate(d) for d in decisions]
        ids_ = [d.finding_id for d in items]
        if sorted(ids_) != sorted(req.finding_ids) or len(set(ids_)) != len(ids_):
            raise ValueError(f"decide every finding of {hold_id} once: {req.finding_ids}")
        decided = m.GuardrailReviewDecided(event="guardrail.review.decided", case_id=req.case_id, hold_id=hold_id, decided_by=by,
                                           role=req.owner_role, decisions=items, decided_at=self.clock())
        with self.pool.connection() as conn:
            won = conn.execute("UPDATE app.holds SET state = 'decided', decision = %s, decided_at = %s "
                               "WHERE hold_id = %s AND owner_role = %s AND state = 'open' RETURNING hold_id",
                               (Jsonb(decided.model_dump(mode="json")), decided.decided_at, hold_id, req.owner_role)).fetchone()
        if not won:
            raise HoldClosed(f"{hold_id} was decided meanwhile")
        try:
            # overwritable for the same reason as a review record: a decision the orchestrator refuses is taken back
            self.objects.put(review_key(req.case_id, f"{hold_id}-{req.owner_role}"), decided.model_dump_json().encode(), write_once=False)
            self.on_hold_decision(decided)
        except BaseException:
            with self.pool.connection() as conn:
                conn.execute("UPDATE app.holds SET state = 'open', decision = NULL, decided_at = NULL WHERE hold_id = %s AND owner_role = %s",
                             (hold_id, req.owner_role))
            raise
        return decided
