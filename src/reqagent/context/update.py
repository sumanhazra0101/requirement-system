"""context.update (architecture-overview.md §4.2 steps 10-11; plan Task 7.8, GAP-008). Sent only after approval. Reads
what was approved and turns it into past data records: the requirements of the approved documents, the reviewers'
decisions, their answers to open questions, the open questions left unanswered (carried to later cases) and the terms
whose meaning research found (known terms in later cases). The layer writes them to case memory and past data, which indexes them."""
import json
from datetime import datetime

from reqagent.context import schemas as s
from reqagent.core import messages as m


def approved_records(cmd: m.ContextUpdate, *, objects, memory, now: datetime) -> s.ApprovedRecords:
    case = memory.get_case(cmd.case_id)
    md = case.metadata if case else None
    keys = dict(case_id=cmd.case_id, review_id=cmd.review_id, approved_at=now, product_area=md.product_area if md else None,
                account_id=md.account.account_id if md and md.account else None,
                participant_ids=[p.participant_id for p in md.participants if p.participant_id] if md else [])
    requirements = {}
    for out in sorted(cmd.approved_outputs, key=lambda o: o.kind != "brd"):  # the BRD states each requirement
        doc = json.loads(objects.get(out.key))
        evidence = doc.get("evidence", {})
        for r in doc.get("requirements", []):
            if r["req_id"] in requirements or "statement" not in r:  # the ERD restates the same requirement for engineers
                continue
            parts = [evidence[w["cite"]]["part_id"] for w in r.get("why", [])  # why -> E<n> -> part (consolidation K9)
                     if w.get("cite") in evidence and evidence[w["cite"]].get("part_id")]
            requirements[r["req_id"]] = s.PastRequirement(record_id=f"{cmd.case_id}:{r['req_id']}", req_id=r["req_id"],
                                                          statement=r["statement"], type=r.get("type"),
                                                          source_part_ids=list(dict.fromkeys(parts)), **keys)
    questions = {q.question_id: q for q in memory.get_open_questions(cmd.case_id)}
    decisions, answers = [], []
    for key in cmd.feedback_keys:
        for f in json.loads(objects.get(key)).get("feedback", []):
            qid = f.get("about", {}).get("question_id")
            if f["type"] == "answer" and qid:
                asked = questions[qid].triggered_by.quote if qid in questions else qid
                answers.append(s.PastAnswer(record_id=f"{cmd.case_id}:{qid}", question_id=qid, question=asked, answer=f["comment"], **keys))
            else:
                decisions.append(s.PastDecision(record_id=f"{cmd.case_id}:{f['feedback_id']}", feedback_id=f["feedback_id"],
                                                type=f["type"], about=f.get("about", {}), text=f["comment"], **keys))
    answered = {a.question_id for a in answers}
    still_open = [s.PastOpenQuestion(record_id=f"{cmd.case_id}:{q.question_id}", question_id=q.question_id, question=q.triggered_by.quote,
                                     source_part_ids=[q.triggered_by.part_id], **keys) for q in questions.values() if q.question_id not in answered]
    terms = []
    for key in cmd.task_results:
        doc = json.loads(objects.get(key)) if objects.exists(key) else {}
        if doc.get("status") == "answered" and (doc.get("answer") or {}).get("term"):  # a research result: the term's meaning
            task_id = key.rsplit("/", 1)[-1].removesuffix(".json")
            terms.append(s.PastTerm(record_id=f"{cmd.case_id}:{task_id}", term=doc["answer"]["term"], meaning=doc["answer"].get("meaning"), **keys))
    return s.ApprovedRecords(case_id=cmd.case_id, review_id=cmd.review_id, requirements=list(requirements.values()),
                             decisions=decisions, answers=answers, terms=terms, open_questions=still_open)
