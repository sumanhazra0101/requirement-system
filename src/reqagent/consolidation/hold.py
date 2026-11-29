"""K8 Hold (consolidation-layer-spec.md §4; architecture-overview.md §4.10). For a stopping class the layer emits
consolidation.held with IDs, classes and locations only, never the matched text, and the orchestrator's hold takes over.
On consolidation.resume: `allow` records the finding as allowed (shown in the review pack) and keeps the text; `fix`
re-drafts that requirement with the owner's comment as an instruction, then its checks and the Guardrails check run
again. A finding that comes back after a fix twice goes to the review marked, and the round goes on. Policy mismatches
and unverified requirements are marks only: they never reach here."""
from reqagent.core import messages as m

REPEATS = 2  # §8: repeats of the same Guardrails finding after fix


def hold_id(case_id: str, round_: int, n: int) -> str:
    return f"hold-{case_id}-r{round_}-{n:02d}"


def held(case_id: str, round_: int, n: int, findings: list[m.Finding]) -> m.ConsolidationHeld:
    return m.ConsolidationHeld(event="consolidation.held", case_id=case_id, round=round_, hold_id=hold_id(case_id, round_, n),
                               findings=findings)


def same(a: m.Finding, b: m.Finding) -> bool:
    """The same finding found again: the same class in the same field of the same requirement."""
    return (a.req_id, a.class_, a.location.get("field")) == (b.req_id, b.class_, b.location.get("field"))


def key(f: m.Finding) -> str:
    """How often a finding was sent back for a fix is counted under this key."""
    return f"{f.req_id}|{f.class_}|{f.location.get('field')}"
