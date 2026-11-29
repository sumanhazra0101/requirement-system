"""What one round of the layer has produced so far, between the boxes. It is saved as the checkpoint when the round is
held (§4), so consolidation.resume continues from it; the documents (K9) and the review pack (K10) are built from it."""
from datetime import datetime

from pydantic import BaseModel

from reqagent.consolidation import schemas as s
from reqagent.core import messages as m


class RoundState(BaseModel):
    command: m.ConsolidationRun
    done: list[str] = []  # the boxes finished, so a run that stopped part-way resumes after the last one (§10)
    inputs: dict[str, s.DraftInput] = {}  # topic_id -> what the drafter got
    drafted: dict[str, s.DraftOutput] = {}  # topic_id -> the drafter's checked answer
    changed: list[str] = []  # the requirements drafted this round (all of them in round 1)
    requirements: list[s.Requirement] = []
    checks: s.RationaleCheckResult = s.RationaleCheckResult(checked=[], rebuilt=[], unverified=[], dropped_steps=[])
    accounting: s.FeedbackAccounting = s.FeedbackAccounting(feedback_resolution=[])
    critics: s.CriticReport | None = None
    fixes: s.CriticFixes | None = None
    policy: s.PolicyCheckOutput = s.PolicyCheckOutput(results=[], policy_flags=[])
    policy_usage: dict = {}
    not_drafted: list[str] = []
    rules_only: list[str] = []
    calls: dict[str, int] = {"draft": 0, "rebuild": 0, "fix": 0, "critic": 0, "hold_fix": 0}
    guardrails_calls: int = 0
    allowed: list[s.AllowedFinding] = []
    marked: list[m.Finding] = []  # Guardrails findings that came back after fix twice: they go to the review marked
    fixes_by_finding: dict[str, int] = {}  # "<req_id>|<class>|<field>" -> fixes asked so far
    holds: int = 0
    pending: list[m.Finding] = []  # the findings of the open hold
    held_at: datetime | None = None  # when the open hold began: time held doesn't count against the round's deadline (§8)
