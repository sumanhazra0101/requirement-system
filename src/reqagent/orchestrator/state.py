"""The orchestrator's graph state: IDs, statuses, counters and keys only, never content (architecture-overview.md §4.4)."""
from typing import TypedDict

CONTENT_KEYS = {"text", "quote", "statement", "comment", "content", "llm_content", "evidence", "body", "details"}


ENVELOPE_KEYS = {"envelope", "incoming"}  # the only places a message envelope may sit: a package.ingested event


class ContentInState(ValueError):
    pass


def _package_envelope(key: str, value) -> None:
    from reqagent.core import messages as m

    try:
        m.PackageIngested.model_validate(value["body"])
    except Exception as e:  # noqa: BLE001 - anything else under these keys is refused
        raise ContentInState(f"{key} must be a package.ingested envelope: {type(e).__name__}") from None


class CaseState(TypedDict, total=False):
    case_id: str
    trace_id: str
    round: int
    cycle: int  # how many consolidations the case has had; part of the step keys, so a second pass is never a replay
    run_id: str  # the run being worked on
    package_ids: list[str]
    envelope: dict  # the package.ingested envelope from the ingestion layer: IDs and keys only
    tasks: dict[str, dict]  # task_id -> {agent, run_id, depends_on, state, attempts, result_key, reason, settled}
    open_question_ids: list[str]
    dispatch_ids: list[str]
    outputs: list[dict]  # {kind, key, renditions, content_sha256}
    review_pack_key: str
    provenance_key: str
    policy_flags: list[dict]  # {req_id, policy_id, mark}
    published: list[dict]  # {kind, version, status, url}
    review: dict  # the decision's IDs and type: review_id, round, decision, decided_by, role, feedback IDs and types
    archive_key: str
    feedback_keys: list[str]
    incoming: dict | None  # a package.ingested envelope that arrived during the review (IDs and keys only)
    version: int  # the last document version published (each draft, and each approval, makes a new one)
    hold: dict | None  # an open Guardrails hold: hold_id, round, findings (IDs and classes), owner roles that decided
    revision: dict  # the current round's revision: revision_id, run_id, feedback_key, feedback_ids (IDs only)
    status: str  # running, done, closed, failed; resuming while a person's resume is under way
    failed_in: str  # the step that failed the run or case
    resumes: int  # how many times a person resumed the case from a failure


def check_update(update, path="") -> None:
    """Refuse any state update that carries content under a content key name. Values come only from typed message
    fields (IDs, keys, URLs, statuses), and keys and URLs may legitimately contain spaces, so values are not judged."""
    if isinstance(update, dict):
        for k, v in update.items():
            if not path and k in ENVELOPE_KEYS and v is not None:
                _package_envelope(k, v)  # a package.ingested envelope: IDs and keys only, checked by its schema
                continue
            if k in CONTENT_KEYS:
                raise ContentInState(f"content key {path}{k} in orchestrator state")
            check_update(v, f"{path}{k}.")
    elif isinstance(update, list):
        for v in update:
            check_update(v, path)

