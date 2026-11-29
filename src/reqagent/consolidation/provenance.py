"""K10 Provenance index and review pack (consolidation-layer-spec.md K10, §5.4).

- Provenance index: IDs only. For each requirement the topics, tasks, parts, policies and feedback its rationale cites;
  for each open question its topic and part. The orchestrator routes feedback with it without reading any content.
- Review pack: what the reviewer reads (every text in it passed the Guardrails check): the requirements with their marks,
  their rationales, the open questions, the policy marks with their reasons, the critic notes, the unverified
  requirements, pending estimates, the feedback resolution, what changed since the last round, and the lists of what
  was not done (GAP-016): topics not drafted, requirements checked by rules only, requirements the Policy Agent did not
  check, Guardrails findings an owner allowed.
- Citations link to the case source viewer, `/cases/{case_id}/parts/{part_id}`, which checks the reader's role (GAP-022)."""
from reqagent.consolidation import schemas as s
from reqagent.consolidation.render.json_doc import CRITIC_MARKS
from reqagent.core.enums import FeedbackType, MarkClass


def citation_link(case_id: str, part_id: str) -> str:
    """A citation's link to the case source viewer, which checks the reader's role before showing the part (GAP-022)."""
    return f"/cases/{case_id}/parts/{part_id}"


def _ids(r: s.Requirement, step_type: str, attr: str) -> list[str]:
    return list(dict.fromkeys(getattr(x.source, attr) for x in r.rationale if x.type == step_type))


def provenance(reqs: list[s.Requirement], intake: s.Intake, src, *, version) -> s.Provenance:
    return s.Provenance(
        case_id=intake.case_id, version=version,
        requirements={r.req_id: s.RequirementProvenance(topic_ids=r.topic_ids, task_ids=_ids(r, "finding", "task_id"),
                                                        part_ids=_ids(r, "evidence", "part_id"), policy_ids=_ids(r, "policy", "policy_id"),
                                                        feedback_ids=_ids(r, "decision", "feedback_id")) for r in reqs},
        open_questions={q.question_id: s.QuestionProvenance(topic_ids=[q.topic_id], part_ids=[q.triggered_by.part_id]) for q in src.questions})


def _pack_mark(mark: str) -> str:
    return f"Critic: {mark[:1].lower()}{mark[1:]}" if mark in CRITIC_MARKS.values() else mark


def critic_notes(state) -> list[s.CriticNote]:
    if not state.critics or not state.fixes:
        return []
    open_ = set(state.fixes.critic_notes)
    reasons = {n.finding_id: n.reason for n in state.fixes.not_fixed}
    out = []
    for f in state.critics.model_findings + state.critics.rule_findings:
        if f.finding_id in open_:
            note = f"{CRITIC_MARKS[f.check]}: {reasons[f.finding_id][:1].lower()}{reasons[f.finding_id][1:]}" if f.finding_id in reasons else f.note
            out.append(s.CriticNote(finding_id=f.finding_id, req_id=f.req_id, req_ids=f.req_ids, note=note or f.check))
    return out


def changes(state, src, *, version: int) -> s.Changes | None:
    """What changed since the previous version (§5.4), by rule from the previous round's draft and review pack."""
    if not src.previous_pack:
        return None
    before = {r["req_id"]: s.Requirement.model_validate(r) for r in src.previous_draft}
    now = {r.req_id: r for r in state.requirements}
    because = {}
    for res in state.accounting.feedback_resolution:
        for rid in res.req_ids:
            because.setdefault(rid, []).append(res.feedback_id)
    flagged = {(f.req_id, "Does not match policy") for f in state.policy.policy_flags if f.mark == MarkClass.does_not_match_policy}
    removed_marks = [s.MarkRemoved(req_id=p["req_id"], mark=p["mark"]) for p in src.previous_pack.get("policy_marks", [])
                     if (p["req_id"], p["mark"]) not in flagged]
    changed = []
    for rid, r in now.items():
        old = before.get(rid)
        if old is None or old.model_dump() == r.model_dump():
            continue
        what = ["statement rewritten"] if r.statement != old.statement else []
        what += [f"{k}: {str(v).replace('_', ' ')}" for k, v in r.fields.items() if old.fields.get(k) != v]
        new_findings = [x for x in r.rationale if x.type == "finding" and x.source.task_id not in _ids(old, "finding", "task_id")]
        what += [f"finding replaced: {x.text.rstrip('.')}" for x in new_findings]
        what += ["policy mark removed" for m in removed_marks if m.req_id == rid]
        reasons = because.get(rid, []) + [x.source.task_id for x in new_findings]
        changed.append(s.Change(req_id=rid, what="; ".join(what) or "rationale changed", because=list(dict.fromkeys(reasons))))
    asked = {q.question_id for q in src.questions}
    open_now = {(n.req_id, tuple(n.req_ids or ())) for n in critic_notes(state)}
    earlier = src.previous_pack.get("critic_notes", [])
    still = [n["finding_id"] for n in earlier if (n.get("req_id"), tuple(n.get("req_ids") or ())) in open_now]
    return s.Changes(from_version=version - 1, to_version=version, changed=changed, added=[r for r in now if r not in before],
                     removed=[r for r in before if r not in now],
                     answered_questions=[q["question_id"] for q in src.previous_pack.get("open_questions", []) if q["question_id"] not in asked],
                     marks_removed=removed_marks, critic_notes_closed=[n["finding_id"] for n in earlier if n["finding_id"] not in still],
                     critic_notes_open=still)


def review_pack(state, intake: s.Intake, src, brd: dict, *, version) -> s.ReviewPack:
    marks = {r["req_id"]: [_pack_mark(x["mark"]) for x in r["marks"]] for r in brd["requirements"]}
    quotes = {(p.req_id, p.policy_id): p.policy_quote for p in state.policy.results}
    return s.ReviewPack(
        case_id=intake.case_id, round=intake.round, review_pack_version=version,
        requirements=[s.PackRequirement(req_id=r.req_id, statement=r.statement, rationale_ref=r.req_id, marks=marks.get(r.req_id, []))
                      for r in state.requirements],
        rationales={r.req_id: r.rationale for r in state.requirements},
        open_questions=[s.PackQuestion(question_id=q.question_id, question=q.triggered_by.quote, source_quote=q.triggered_by.quote,
                                       part_id=q.triggered_by.part_id) for q in src.questions],
        policy_marks=[s.PolicyMark(req_id=f.req_id, policy_id=f.policy_id, mark="Does not match policy", reason=f.reason,
                                   policy_quote=quotes.get((f.req_id, f.policy_id))) for f in state.policy.policy_flags
                      if f.mark == MarkClass.does_not_match_policy],
        critic_notes=critic_notes(state), unverified=state.checks.unverified,
        pending_estimates=[r.req_id for r in state.requirements if r.estimate is None],
        feedback_resolution=state.accounting.feedback_resolution, changes_since_last_round=changes(state, src, version=version)
        if isinstance(version, int) else None, feedback_types=list(FeedbackType),
        not_drafted=state.not_drafted, rules_only=state.rules_only,
        policy_unchecked=sorted({f.req_id for f in state.policy.policy_flags if f.mark == MarkClass.policy_unchecked}),
        allowed_findings=state.allowed)
