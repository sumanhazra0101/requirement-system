"""K11 Completion (consolidation-layer-spec.md K11, §6): consolidation.completed, as reqagent.core.messages has it.

Outputs are the BRD and the ERD, each with its Markdown and PDF and the SHA-256 of its canonical JSON (the Publisher
checks it, architecture-overview.md §4.11). `open_items` counts open questions and unverified requirements; pending
estimates and critic notes are listed in the review pack, not counted. Usage counts the layer's own model calls, the
Policy Agent's, and the Guardrails calls. Policy flags carry IDs and marks only; their reasons stay in the review pack."""
from datetime import datetime

from reqagent.core import ids
from reqagent.core import messages as m


def outputs(case_id: str, version, docs: dict[str, dict]) -> list[m.Output]:
    return [m.Output(kind=k, key=ids.output_key(case_id, k, version, "json"), content_sha256=docs[k]["content_sha256"],
                     renditions={f: ids.output_key(case_id, k, version, f) for f in ("md", "pdf")}) for k in ("brd", "erd")]


def usage(state) -> dict:
    own = sum(state.calls.values())
    return {"llm_calls": own + state.policy_usage.get("llm_calls", 0),
            "consolidation": {"llm_calls": own, "detail": dict(state.calls)},
            "policy_agent": state.policy_usage, "guardrails_calls": state.guardrails_calls}


def completed(*, case_id: str, run_id: str | None, version, docs: dict[str, dict], open_items: int, policy_flags, usage: dict,
              finished_at: datetime, final: bool = False, provenance_version=None) -> m.ConsolidationCompleted:
    return m.ConsolidationCompleted(
        event="consolidation.completed", run_id=run_id, case_id=case_id, final=final, outputs=outputs(case_id, version, docs),
        open_items=open_items, provenance_key=ids.provenance_key(case_id, provenance_version or version),
        review_pack_key=ids.review_pack_key(case_id, version),
        policy_flags=[m.PolicyFlag(req_id=f.req_id, policy_id=f.policy_id, mark=f.mark) for f in policy_flags],
        usage=usage, finished_at=finished_at)
