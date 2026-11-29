"""K4 Feedback accounting (consolidation-layer-spec.md K4, §5.3). Rule, rounds 2 and later.

Every feedback point the command names is accounted for: `addressed` names the requirements it changed, each of which
has a rationale step citing the feedback (a decision step, for answer, edit and the scoped-context types) or the re-run
task (a finding step, for recheck: the re-run of a task the requirement cited, by the previous provenance index; for the
scoped-context types, a task new this round); `not_addressed` says why. A point the command names that the review record doesn't
hold is listed in `missing`. `accept_flag` changes nothing: the mark stays, recorded as accepted. The `how` texts are
written by code from the IDs, never by a model."""
from reqagent.consolidation import schemas as s
from reqagent.core import messages as m


def _cites(r: s.Requirement, *, feedback_id: str | None = None, task_ids=()) -> bool:
    return any((x.type == "decision" and x.source.feedback_id == feedback_id) or
               (x.type == "finding" and x.source.task_id in task_ids) for x in r.rationale)


def account(feedback: list[m.FeedbackItem], feedback_ids: list[str], requirements: list[s.Requirement],
            tasks: list[m.TaskRef], previous_provenance: dict | None = None) -> s.FeedbackAccounting:
    new_tasks = {t.task_id for t in tasks}
    cited = {rid: set(p["task_ids"]) for rid, p in (previous_provenance or {}).get("requirements", {}).items()}
    out = []
    for f in feedback:
        target = f.about.get("req_id")
        if f.type == "accept_flag":
            out.append(s.FeedbackResolution(feedback_id=f.feedback_id, status="addressed", req_ids=[target] if target else [],
                                            how=f"The mark stays on {target}, accepted by the reviewer."))
            continue
        if f.type == "remove":
            gone = target and target not in {r.req_id for r in requirements}
            out.append(s.FeedbackResolution(feedback_id=f.feedback_id, status="addressed", req_ids=[target], how=f"{target} removed.")
                       if gone else s.FeedbackResolution(feedback_id=f.feedback_id, status="not_addressed",
                                                         reason=f"{target} is still in the draft."))
            continue
        reruns = {t.task_id for t in tasks if t.rerun_of and t.rerun_of in cited.get(target, set())} if f.type == "recheck" else \
            new_tasks if f.type in ("missing_or_wrong", "add") else set()
        changed = [r.req_id for r in requirements if _cites(r, feedback_id=f.feedback_id) or
                   (reruns and (target is None or r.req_id == target) and _cites(r, task_ids=reruns))]
        if not changed:
            out.append(s.FeedbackResolution(feedback_id=f.feedback_id, status="not_addressed",
                                            reason="No re-drafted requirement cites this feedback point or a task re-run for it."))
            continue
        how = f"{', '.join(changed)} " + ("now cite the re-run task." if f.type == "recheck" and not any(
            _cites(r, feedback_id=f.feedback_id) for r in requirements) else f"each have a decision step citing {f.feedback_id}.")
        if q := f.about.get("question_id"):
            how += f" Open question {q} is answered."
        out.append(s.FeedbackResolution(feedback_id=f.feedback_id, status="addressed", req_ids=changed, how=how))
    seen = {f.feedback_id for f in feedback}
    return s.FeedbackAccounting(feedback_resolution=out, missing=[f for f in feedback_ids if f not in seen])
