"""Warm-up (context-layer-spec.md C2; plan Task 7.2). Rule-based. Collects what is already known before the Brain
reads anything: the case brief from the manifest's metadata and the playbook, known terms from the glossary and from
earlier cases, a past data lookup by exact keys (account, participants, product area; capped at the brief size limit, most recent first), the policy index
(the policies in scope for the case) and topics carried over from earlier cases."""
from datetime import date

from reqagent.context import schemas as s


def _fits(values: list[str], value: str | None) -> bool:
    return "*" in values or value in values


def policy_index(policies, case_type: str | None, product_area: str | None, region: str | None, on: date) -> list[s.PolicyIndexEntry]:
    out = []
    for pid in sorted({p.policy_id for p in policies.all()}):
        try:
            p = policies.active(pid, on)
        except ValueError:  # no version in force yet
            continue
        sc = p.scope
        if _fits(sc.get("case_types", ["*"]), case_type) and _fits(sc.get("product_areas", ["*"]), product_area) \
                and _fits(sc.get("regions", ["*"]), region):
            out.append(s.PolicyIndexEntry(policy_id=p.policy_id, version=p.version, kind=p.kind, title=p.title))
    return out


def _seeded(history: s.History) -> list[s.Topic]:
    """Approved requirements and open questions of earlier cases, as topics carried over."""
    topics = [s.Topic(topic_id=f"H{n}", label=r.req_id, members=[s.Member(item_id=r.record_id, quote=r.statement)],
                      status="carried_over", confidence=1.0)
              for n, r in enumerate(history.approved_requirements, start=1)]
    start = len(topics) + 1
    return topics + [s.Topic(topic_id=f"H{n}", label=q.get("question_id", f"H{n}"),
                             members=[s.Member(item_id=q.get("record_id", f"H{n}"), quote=q.get("question", ""))],
                             status="carried_over", confidence=1.0)
                     for n, q in enumerate(history.open_questions, start=start)]


def warm_up(case_id: str, *, memory, past_data, config, policies, today: date) -> tuple[s.CaseBrief, s.CaseWarmed]:
    case = memory.get_case(case_id)
    md = case.metadata
    account = md.account if md else None
    product_area = md.product_area if md else None
    parts = memory.get_parts(case_id)
    past = past_data.lookup(s.PastDataQuery(account_id=account.account_id if account else None,
                                            participant_ids=[p.participant_id for p in (md.participants if md else []) if p.participant_id],
                                            product_area=product_area))
    limit = config.playbook.settings.brief_max_items
    kept = {"approved_requirements": past.approved_requirements, "decisions": past.decisions, "open_questions": past.open_questions}
    room, omitted = limit, 0
    for name, items in kept.items():  # most recent first, until the brief is full; the rest are counted
        kept[name], omitted, room = items[:room], omitted + max(len(items) - room, 0), max(room - len(items), 0)
    history = s.History(previous_cases=past.previous_cases, **kept)
    glossary = next((g for g in config.glossaries if g.product_area == product_area), None)
    meetings = []
    for mt in md.meetings if md else []:
        speakers = {p.speaker["label"]: f'{p.speaker["proposed_participant"]} ({p.speaker["confidence"]})'
                    for p in parts if p.source == mt.file and p.speaker and p.speaker.get("proposed_participant")}
        meetings.append(s.BriefMeeting(meeting_id=mt.meeting_id, file=mt.file, sequence=mt.sequence,
                                       speaker_proposals=dict(sorted(speakers.items()))))
    seeded = _seeded(history)
    past_cases = {p["participant_id"]: p["past_cases"] for p in past.participant_profiles}
    brief = s.CaseBrief(
        case_id=case_id, playbook=config.playbook.id, account=account, product_area=product_area,
        participants=[s.BriefParticipant(participant_id=p.participant_id, name=p.name, org=p.org, side=p.side, role=p.role,
                                         past_cases=past_cases.get(p.participant_id, 0))
                      for p in (md.participants if md else []) if p.participant_id],
        meetings=meetings, files=case.files,
        known_terms=s.KnownTerms(from_glossary=[t["term"] for t in glossary.terms] if glossary else [], from_history=past.known_terms),
        history=history, seeded_topics=seeded,
        policy_index=policy_index(policies, md.case_type if md else None, product_area, account.region if account else None, today),
        notes=([] if past.previous_cases else ["First case for this account: no past data yet."]) +
              ([f"{omitted} older history items are not in the brief (limit {limit})."] if omitted else []))
    memory.put_brief(brief)
    return brief, s.CaseWarmed(event="case.warmed", case_id=case_id, seeded_topics=len(seeded))
