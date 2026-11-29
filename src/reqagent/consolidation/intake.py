"""K1 Intake (consolidation-layer-spec.md K1): checks the command and reads everything the round needs.

Checks: every task listed is closed, every result_key exists, the round fits the previous outputs named. A failed check ends
the run with consolidation.failed, internal_error (§10). Reads, read-only: the topics with their member items and quotes,
the open questions (case memory, D2), every result document, the brief's four facts, and in rounds 2+ the previous
outputs and the feedback. Results are grouped by topic through each task's topic_id.

Besides the spec's consolidation context (`Intake`) it returns `Sources`: what later steps check quotes against and cite
(parts, the full result documents, the policies each topic's tasks carry, the previous version)."""
import json
import re
from dataclasses import dataclass, field
from datetime import date

from reqagent.consolidation import Failed
from reqagent.consolidation import schemas as s
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode, TaskState


@dataclass
class Sources:
    parts: dict = field(default_factory=dict)  # part_id -> StoredPart
    docs: dict = field(default_factory=dict)  # task_id -> result document (dict)
    failed: dict = field(default_factory=dict)  # task_id -> reason code
    topic_policies: dict = field(default_factory=dict)  # topic_id -> [TaskPolicy], from the topic's tasks (D14)
    questions: list = field(default_factory=list)  # the open questions named by the command
    previous: dict = field(default_factory=dict)  # kind -> the previous version's canonical JSON (rounds 2+)
    previous_pack: dict | None = None  # the previous version's review pack (rounds 2+)
    previous_draft: list = field(default_factory=list)  # the previous round's checked requirements (rounds 2+, D27)
    previous_provenance: dict | None = None  # the previous version's provenance index (rounds 2+): it keeps req_ids stable
    feedback_role: str | None = None  # who gave the previous review's feedback
    files: dict = field(default_factory=dict)  # file name -> {scheduled_at, duration_s}: what its label for people is made of
    pages: dict = field(default_factory=dict)  # (task_id, source_id) -> the stored public page a result cites


def _topic_number(topic_id: str) -> int:
    return int(re.sub(r"\D", "", topic_id) or 0)


def _summary(doc: dict) -> s.ResultSummary:
    answer = doc.get("answer") or {}
    record = answer.get("record_summary")
    return s.ResultSummary(
        status=doc["status"], summary_verdict=answer.get("summary_verdict"), meaning=answer.get("meaning"),
        record_summary=s.ResultRecord(entity_id=answer["entity_id"], status=record["status"], title=record["title"]) if record else None,
        sources=[s.ResultSource(source_id=x["source_id"], quote=x["quote"]) for x in doc.get("sources", [])])


def file_facts(case_id: str, stored, parts, objects) -> dict[str, dict]:
    """Per file, what the documents' label for people is made of (K9): a meeting's date from the case metadata, and a
    recording's duration from its file record in the package manifest. Anything missing is left out of the label."""
    out: dict[str, dict] = {}
    for mt in (stored.metadata.meetings if stored and stored.metadata else []):
        if mt.scheduled_at:
            out.setdefault(mt.file, {})["scheduled_at"] = mt.scheduled_at.isoformat()
    calls = {p.source for p in parts if p.kind in ("audio_clip", "video_clip")}
    for pkg in stored.packages if stored else []:
        key = ids.manifest_key(case_id, pkg)
        for f in json.loads(objects.get(key)).get("files", []) if objects.exists(key) else []:
            record = key.removesuffix("manifest.json") + (f.get("record_key") or "")
            if f["file_name"] in calls and f.get("record_key") and objects.exists(record):
                quality = (json.loads(objects.get(record)).get("extraction") or {}).get("quality") or {}
                if "duration_s" in quality:
                    out.setdefault(f["file_name"], {})["duration_s"] = quality["duration_s"]
    return out


def stored_pages(case_id: str, docs: dict, objects) -> dict[tuple[str, str], dict]:
    """The stored public pages the results cite (`<page source_id>-<block_id>`), for their title and section (K9)."""
    out = {}
    for task_id, doc in docs.items():
        for x in doc.get("sources", []):
            key = ids.page_key(case_id, f"{task_id}/{x['source_id'].rsplit('-', 1)[0]}")  # pages are kept per task
            if x["kind"] == "public_page" and objects.exists(key):
                page = json.loads(objects.get(key))
                if page.get("task_id") in (None, task_id):
                    out[(task_id, x["source_id"])] = page
    return out


def _read(objects, key: str, what: str):
    if not objects.exists(key):
        raise Failed(ReasonCode.internal_error, f"{what} {key} is missing")
    return json.loads(objects.get(key))


def intake(cmd: m.ConsolidationRun, *, memory, objects) -> tuple[s.Intake, Sources]:
    case_id = cmd.case_id
    open_ = [t.task_id for t in cmd.tasks if not TaskState(t.status).settled]
    if open_:
        raise Failed(ReasonCode.internal_error, f"tasks not closed: {', '.join(open_)}")
    # The spec checks the round against the case record, which is the orchestrator's; layers meet only through its
    # messages, so the round is checked against the versions the command names: none in round 1, round n-1 after.
    if (cmd.round == 1) != (not cmd.previous_outputs):
        raise Failed(ReasonCode.internal_error, f"round {cmd.round} with {len(cmd.previous_outputs)} previous outputs")
    src = Sources()
    src.docs = {t.task_id: _read(objects, t.result_key, f"the result of {t.task_id}") for t in cmd.tasks}
    reused = {tid: d for tid in cmd.reused_task_ids if objects.exists(key := ids.result_key(case_id, tid))
              for d in [json.loads(objects.get(key))]}
    src.docs |= reused
    src.failed = {f.task_id: f.reason for f in cmd.failed_tasks}
    results = {tid: _summary(doc) for tid, doc in src.docs.items()} | {tid: s.ResultSummary(status="failed") for tid in src.failed}

    tasks = {t["task_id"]: t for t in memory.get_tasks(case_id)}
    # A re-run gets its ID from the orchestrator (§4.8) and belongs to its original task's topic. The link comes only
    # with the round that re-ran it, so it is kept (in this layer's work area) for the rounds that reuse the result.
    links_key = f"case/{case_id}/work/reruns.json"
    links = json.loads(objects.get(links_key)) if objects.exists(links_key) else {}
    new = {t.task_id: t.rerun_of for t in cmd.tasks if t.rerun_of and links.get(t.task_id) != t.rerun_of}
    if new:
        links |= new
        objects.put(links_key, json.dumps(links, sort_keys=True).encode(), write_once=False)
    for task_id, original in links.items():
        while original in links and original not in tasks:  # a re-run of a re-run
            original = links[original]
        if task_id not in tasks and original in tasks:
            tasks[task_id] = tasks[original]
    for task_id in [t for t in results if t not in tasks and t in src.failed and t not in src.docs]:
        del results[task_id]  # a failed resend with no link to its original (§4.5 step 4): the original's failure counts
    unknown = sorted(set(results) - set(tasks))
    if unknown:
        raise Failed(ReasonCode.internal_error, f"tasks not in case memory: {', '.join(unknown)}")
    questions = {q.question_id: q for q in memory.get_open_questions(case_id)}
    missing = [q for q in cmd.open_questions if q not in questions]
    if missing:
        raise Failed(ReasonCode.internal_error, f"open questions not in case memory: {', '.join(missing)}")
    src.questions = [questions[q] for q in cmd.open_questions]
    by_topic_question = {q.topic_id: q.question_id for q in src.questions}
    items = {i.item_id: i for i in memory.get_items(case_id)}
    topics = []
    for t in sorted(memory.get_topics(case_id), key=lambda t: _topic_number(t.topic_id)):
        task_ids = [tid for tid in results if tasks[tid]["topic_id"] == t.topic_id]  # in the command's order
        src.topic_policies[t.topic_id] = list({p.policy_id: p for tid in task_ids
                                               for p in memory.get_task(case_id, tasks[tid]["task_id"]).policies}.values())
        members = [s.Member(item_id=x.item_id, part_id=items[x.item_id].part_ids[0], quote=x.quote) for x in t.members if x.item_id in items]
        topics.append(s.IntakeTopic(topic_id=t.topic_id, label=t.label, members=members, task_results=task_ids,
                                    open_question=by_topic_question.get(t.topic_id)))
    src.parts = {p.part_id: p for p in memory.get_parts(case_id)}

    brief, stored = memory.get_brief(case_id), memory.get_case(case_id)
    src.files, src.pages = file_facts(case_id, stored, src.parts.values(), objects), stored_pages(case_id, src.docs, objects)
    account = brief.account if brief else None
    day = re.match(r"pkg-(\d{4}-\d{2}-\d{2})-", stored.created_from) if stored else None  # the date the case came in
    facts = s.CaseFacts(account_id=account and account.account_id, company=account and account.company,
                        product_area=brief and brief.product_area, case_date=date.fromisoformat(day[1]) if day else None)

    feedback = []
    if cmd.feedback_key:
        review = _read(objects, cmd.feedback_key, "the review record")
        src.feedback_role = review.get("role")
        feedback = [m.FeedbackItem.model_validate(f) for f in review.get("feedback", []) if f["feedback_id"] in cmd.feedback_ids]
    for out in cmd.previous_outputs:
        src.previous[out.kind] = _read(objects, out.key, "the previous output")
    if src.previous:
        version = src.previous["brd"]["version"]
        if version != cmd.round - 1:
            raise Failed(ReasonCode.internal_error, f"round {cmd.round}, but the previous outputs are version {version}")
        src.previous_pack = _read(objects, ids.review_pack_key(case_id, version), "the previous review pack")
        src.previous_draft = _read(objects, ids.draft_requirements_key(case_id, version), "the previous draft")["requirements"]

    return s.Intake(case_id=case_id, round=cmd.round, case_facts=facts, topics=topics, results=results,
                    policy_index=[p.model_dump() for p in brief.policy_index] if brief else [],
                    previous_outputs=cmd.previous_outputs or None, feedback=feedback), src
