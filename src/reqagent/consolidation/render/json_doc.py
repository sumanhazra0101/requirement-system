"""K9 canonical JSON of the BRD and the ERD (consolidation-layer-spec.md K9: Canonical JSON, After approval).

No model writes text here: every sentence comes from a checked requirement, its rationale, or a fixed label. The
document is built in the spec's section order and validated against reqagent.brd/1.0 or reqagent.erd/1.0.
- `doc_id` has no version (D30, `brd-RC-2026-0142`); the version is its own field; files are `brd_v<n>.*`.
- Why: the rationale's non-inference steps, numbered again, each with its citation; the conclusion is the last inference.
- Citations: E for case material (in the order the requirements first cite them, then the open questions), F for findings
  (in the order of the command's tasks, then of each result's sources), P for policies.
- Checks: the live records the requirement's findings read, and the Policy Agent's results (not_applicable is left out).
- Marks: policy marks, unverified, then the critics' open findings, then Guardrails findings that came back after fix.
- Sources are labelled for people by rule (`Labels`): a call by the company, its date and its length ("Call with
  Globex, 14 Oct 2026 (39 min 44 s)"), a document by the title and version in its front matter ("PRD v0.3"), a chat by
  its platform and channel ("Slack #proj-genai-dlp"), tickets, a public page by its title, a policy by ID and version.
  The evidence "Where" uses the same labels. A past-data search shows its searches, and "No earlier decision found."
- `content_sha256` is the SHA-256 of the document without that field, as canonical JSON (sorted keys, no spaces)."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import PurePosixPath

from reqagent.consolidation import schemas as s
from reqagent.core import ids
from reqagent.core.enums import DocStatus, MarkClass, PolicyResult

LABELS = {"channel": "Channel", "enforcement_mode": "Enforcement", "user_group": "User group"}
CRITIC_MARKS = {"unconfirmed_basis": "Unconfirmed basis", "acceptance_criteria_present": "No acceptance criteria",
                "vague_terms": "Vague terms", "ambiguity": "Ambiguous"}
CALL_KINDS = {"audio_clip": "call", "video_clip": "call", "chat_message": "chat", "email": "email"}
NO_RECORD = "No earlier decision found."
UNCONFIRMED = "Rests on an agreement no record confirms."
DATE_FILTERS = {"decided_from", "decided_to"}


def _words(value) -> str:
    """A field value as words: `browser_upload` is "browser upload"; in three words or more with no "and"/"or", the
    words before the last one modify it, so they are hyphenated (`coding_assistant_plugin`: "coding-assistant plugin")."""
    words = str(value).split("_")
    if len(words) > 2 and not {"and", "or"} & set(words):
        return f"{'-'.join(words[:-1])} {words[-1]}"
    return " ".join(words)


def details_text(fields: dict) -> str:
    """The ERD's `details`: the requirement's fields as words ("Channel: browser upload · Enforcement: block · Tracked in
    DLP-482"). Built by code from the fields, so the Guardrails check sees exactly this text."""
    order = sorted(fields, key=lambda k: (k == "tracked_in", k not in LABELS, list(LABELS).index(k) if k in LABELS else 0))
    return " · ".join(f"Tracked in {fields[k]}" if k == "tracked_in" else
                      f"{LABELS.get(k, k.replace('_', ' ').capitalize())}: {_words(fields[k])}" for k in order)


def content_hash(doc: dict) -> str:
    body = {k: v for k, v in doc.items() if k != "content_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode()).hexdigest()


def _when(at: str | None) -> str:
    return datetime.fromisoformat(at.replace("Z", "+00:00")).strftime("%d %b %Y %H:%M UTC") if at else ""


def _day(at: str | None) -> str:
    return _when(at)[:11].strip()


def _speaker(sp: dict | None) -> str | None:
    """By organisation and role, never by name; an attribution nobody confirmed says so."""
    if not sp or not (sp.get("org") or sp.get("role")):
        return None
    who = " ".join(filter(None, [sp.get("org"), sp.get("role")]))
    return who if sp.get("status") == "confirmed" else f"{who} (speaker proposed by transcription, not confirmed)"


def _front_matter_label(text: str) -> str | None:
    """"PRD v0.3" from front matter `title: "PRD: GenAI data loss prevention…"` and `version: 0.3 (draft)`."""
    meta = dict(re.findall(r"^(\w+):\s*(.+?)\s*$", text, re.M))
    title = meta.get("title", "").strip("\"'")
    if not title:
        return None
    version = meta.get("version", "").split(" ")[0]
    return title.split(":")[0].strip() + (f" v{version}" if version else "")


def _searches(doc: dict) -> str:
    """A past-data search for people: "Past data, 3 searches (account, then without date range, then without account),
    15 Oct 2026". The first search is named by its filters, each next one by the filters it dropped."""
    searches = [x for x in (doc.get("search_record") or {}).get("searches", []) if x.get("tool") == "past_data.search"]
    if not searches:
        return f"Past data search, {_day(doc.get('finished_at'))}".rstrip(", ")
    name = lambda keys: " and ".join(dict.fromkeys("date range" if k in DATE_FILTERS else k.removesuffix("_id").replace("_", " ")  # noqa: E731
                                                   for k in keys))
    steps, before = [], None
    for x in searches:
        f = x.get("filters") or {}
        steps.append((name([k for k in f if k not in DATE_FILTERS]) or "everything") if before is None else
                     f"without {name([k for k in before if k not in f])}")
        before = f
    n = len(searches)
    return f"Past data, {n} search{'es' if n > 1 else ''} ({', then '.join(steps)}), {_day(doc.get('finished_at'))}"


class Labels:
    """Sources as people name them, by rule from the part and its file's metadata (case metadata, package manifest)."""

    def __init__(self, intake: s.Intake, src):
        self.company, self.files, self.parts, self.pages = intake.case_facts.company, src.files, src.parts, src.pages
        self.titles = {p.source: label for p in src.parts.values()
                       if p.visibility == "metadata" and (p.text or "").startswith("---") and (label := _front_matter_label(p.text))}

    def part(self, part, *, long: bool = False) -> str:
        """The part's file: a call by company and date (and, `long`, its length), a chat by platform and channel, a
        document by its front-matter title and version; otherwise the file name."""
        loc, facts = part.locator or {}, self.files.get(part.source, {})
        if part.kind in ("audio_clip", "video_clip"):
            day = _day(facts.get("scheduled_at")) or "".join(re.findall(r"\d{4}-\d{2}-\d{2}", part.source)[:1])
            label = ", ".join(filter(None, [f"Call with {self.company}" if self.company else "Call", day]))
            if long and (secs := round(facts.get("duration_s") or 0)):
                label += f" ({secs // 60} min {secs % 60} s)"
            return label
        if "message_id" in loc or "channel" in loc:
            platform, _, channel = PurePosixPath(part.source).stem.partition("_")
            if platform.lower() in ("slack", "teams") and channel:
                return f"{platform.capitalize()} #{channel}"
            return f"Chat #{loc.get('channel')}" if loc.get("channel") else part.source
        return self.titles.get(part.source, part.source)

    def part_where(self, part) -> str:
        loc = part.locator or {}
        at = loc.get("start", "").split(".")[0] or " > ".join(loc.get("heading_path", []))
        line = f"line {loc['line_start']}" if "line_start" in loc else (f"message {loc['message_id']}" if "message_id" in loc else "")
        return ", ".join(filter(None, [self.part(part), at, line]))

    def page(self, task_id: str, source: dict) -> tuple[str, str]:
        """(label, where) of a public page: "Public page on the Copilot Workspace plugin", "docs.vendor.example/…,
        section 2". The title is the page's first heading, the section the last heading at or before the quoted block."""
        url, _, block = source["ref"].split("://", 1)[-1].partition("#")
        page = self.pages.get((task_id, source["source_id"])) or {}
        blocks = page.get("blocks", [])
        heads = [b for b in blocks if b["locator"].startswith("heading ")]
        title = re.sub(r"^(The|A|An) ", lambda m: m[1].lower() + " ", heads[0]["text"]) if heads else url.split("/")[0]
        upto = next((i for i, b in enumerate(blocks) if b["block_id"] == block), None)
        section = next((b["locator"].split(" ")[1] for b in reversed(blocks[:upto + 1]) if b["locator"].startswith("heading ")), None) \
            if upto is not None else None
        return f"Public page on {title}", ", ".join(filter(None, [url, f"section {section}" if section else (block and f"block {block}")]))


class Citations:
    """The evidence map, the reference of each cited source, and the sources used, labelled for people."""

    def __init__(self, reqs, intake: s.Intake, src, policies):
        self.evidence: dict[str, dict] = {}
        self.ref: dict[tuple, str] = {}
        self.labels = Labels(intake, src)
        self.case_sources = [self.labels.part(src.parts[x.part_id], long=True) for t in intake.topics for x in t.members
                             if x.part_id in src.parts]
        self.tickets: list[str] = []
        self.pages: list[str] = []
        steps = [x for r in reqs for x in r.rationale if x.source]
        for x in steps:
            if x.type == "evidence":
                self._part(x.source.part_id, x.source.quote, src)
        for q in src.questions:
            self._part(q.triggered_by.part_id, q.triggered_by.quote, src)
        order = list(intake.results)
        findings = sorted({(x.source.task_id, x.source.source_id): x.source.quote for x in steps if x.type == "finding"}.items(),
                          key=lambda kv: (order.index(kv[0][0]) if kv[0][0] in order else len(order), self._pos(src, *kv[0])))
        for (task_id, source_id), quote in findings:
            doc = src.docs.get(task_id)
            kind, where = self._finding_where(doc, source_id, src) if doc else ("failed_task", f"Task {task_id} (failed)")
            if source_id == "search_record" and quote == "no_record":
                quote = NO_RECORD
            self._add("F", ("finding", task_id, source_id), {"kind": kind, "where": where, "task_id": task_id, "quote": quote})
        self.policies = []
        for x in steps:
            if x.type == "policy" and ("policy", x.source.policy_id) not in self.ref:
                p = policies.get(x.source.policy_id, x.source.version)
                self.policies.append(f"Policy {p.policy_id} v{p.version}")
                self._add("P", ("policy", p.policy_id), {"kind": "policy", "where": f"{p.policy_id}, version {p.version}",
                                                         "policy_id": p.policy_id, "quote": p.statement})

    @property
    def sources(self) -> list[str]:
        """The sources used, as the Summary lists them: case material, tickets, public pages, policies."""
        tickets = list(dict.fromkeys(self.tickets))
        ticket = [f"Ticket{'s' if len(tickets) > 1 else ''} {', '.join(tickets)}"] if tickets else []
        return list(dict.fromkeys(self.case_sources + ticket + self.pages + self.policies))

    def _finding_where(self, doc: dict, source_id: str, src) -> tuple[str, str]:
        if source_id == "search_record":
            return "search_record", _searches(doc)
        x = next(y for y in doc.get("sources", []) if y["source_id"] == source_id)
        ref, read = x["ref"], f"read {_when(x['retrieved_at'])}" if x.get("retrieved_at") else ""
        if x["kind"] == "live_record" and ":" in ref:
            system, _, rest = ref.partition(":")
            entity, _, field_ = rest.partition("#")
            if system == "ticket_system":
                self.tickets.append(entity)
            where = f"{'Ticket' if system == 'ticket_system' else system} {entity}" + (f", {field_}" if field_ else "")
        elif x["kind"] == "public_page":
            label, where = self.labels.page(doc["task_id"], x)
            self.pages.append(label)
        elif x["kind"] == "evidence_part" and (part := src.parts.get(ref.rsplit("/", 1)[-1])):
            self.case_sources.append(self.labels.part(part, long=True))
            where = self.labels.part_where(part)
        else:
            where = ref.split("://", 1)[-1]
        return x["kind"], ", ".join(filter(None, [where, read]))

    @staticmethod
    def _pos(src, task_id, source_id) -> int:
        ids_ = [y["source_id"] for y in (src.docs.get(task_id) or {}).get("sources", [])]
        return ids_.index(source_id) if source_id in ids_ else len(ids_)

    def _add(self, letter: str, key: tuple, entry: dict) -> None:
        if key not in self.ref:
            self.ref[key] = f"{letter}{sum(k.startswith(letter) for k in self.evidence) + 1}"
            self.evidence[self.ref[key]] = entry

    def _part(self, part_id: str, quote: str, src) -> None:
        part = src.parts.get(part_id)
        entry = {"kind": CALL_KINDS.get(part.kind, "document") if part else "document",
                 "where": self.labels.part_where(part) if part else part_id}
        if part:
            self.case_sources.append(self.labels.part(part, long=True))
        if part and (who := _speaker(part.speaker)):
            entry["speaker"] = who
        self._add("E", ("part", part_id), entry | {"part_id": part_id, "quote": quote})

    def of(self, x: s.RationaleStep) -> str | None:
        if x.type == "evidence":
            return self.ref.get(("part", x.source.part_id))
        if x.type == "finding":
            return self.ref.get(("finding", x.source.task_id, x.source.source_id))
        if x.type == "policy":
            return self.ref.get(("policy", x.source.policy_id))
        return None  # a decision is shown under "Decisions made in review"


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:] if text else text


def _unconfirmed(r: s.Requirement, src, cite: Citations, note: str | None) -> dict:
    """An unconfirmed basis that a past-data search found no record of: the spec's text, citing that search. Any other
    unconfirmed basis keeps the critic's note."""
    for x in r.rationale:
        doc = src.docs.get(x.source.task_id) if x.type == "finding" and x.source.source_id == "search_record" else None
        if doc and not (doc.get("answer") or {}).get("matched_records"):
            return {"mark": CRITIC_MARKS["unconfirmed_basis"], "detail": UNCONFIRMED, "cite": cite.of(x)}
    return {"mark": CRITIC_MARKS["unconfirmed_basis"], "detail": note}


def _marks(r: s.Requirement, state, src, cite: Citations, unverified: dict) -> list[dict]:
    out = []
    for f in state.policy.policy_flags:
        if f.req_id != r.req_id:
            continue
        if f.mark == MarkClass.does_not_match_policy:
            out.append({"mark": "Does not match policy", "detail": f"{f.policy_id}: {_lower_first(f.reason or '')}".rstrip(": "),
                        "cite": cite.ref.get(("policy", f.policy_id))})
        elif f.mark == MarkClass.policy_unchecked and not any(x["mark"] == "Policy unchecked" for x in out):
            out.append({"mark": "Policy unchecked", "detail": f.reason})
    if r.req_id in unverified:
        out.append({"mark": "Unverified", "detail": "; ".join(unverified[r.req_id])})
    open_ = set(state.fixes.critic_notes) if state.fixes else set()
    reasons = {n.finding_id: n.reason for n in state.fixes.not_fixed} if state.fixes else {}
    findings = (state.critics.model_findings + state.critics.rule_findings) if state.critics else []
    for f in findings:
        if f.finding_id in open_ and f.req_id == r.req_id and f.check == "unconfirmed_basis":
            out.append(_unconfirmed(r, src, cite, reasons.get(f.finding_id) or f.note))
        elif f.finding_id in open_ and f.req_id == r.req_id and f.check in CRITIC_MARKS:
            out.append({"mark": CRITIC_MARKS[f.check], "detail": reasons.get(f.finding_id) or f.note})
    for f in state.marked:
        if f.req_id == r.req_id:
            out.append({"mark": "Guardrails finding", "detail": f"{f.class_} in {f.location.get('field')}, not fixed after two tries"})
    return [{k: v for k, v in x.items() if v is not None} for x in out]


def _coverage(r: s.Requirement, src, cite: Citations) -> list[str]:
    """The ERD's coverage note: a finding shows a ticket other than the requirement's own leaves the case out ("Not
    covered by DLP-482, which excludes pasted prompts [F2]")."""
    # ponytail: "leaves X out" is the drafter's wording for a ticket's out-of-scope line; a typed finding field would be sturdier
    out = []
    for x in r.rationale:
        doc = (src.docs.get(x.source.task_id) or {}) if x.type == "finding" else {}
        entity = (doc.get("answer") or {}).get("entity_id") if doc.get("agent") == "live_system_verifier" else None
        if entity and entity != r.fields.get("tracked_in") and (gap := re.search(r"\bleaves (.+?) out\b", x.text)):
            out.append(f"Not covered by {entity}, which excludes {gap[1]}" + (f" [{c}]" if (c := cite.of(x)) else ""))
    return out


def _requirement(kind: str, r: s.Requirement, state, src, cite: Citations, unverified: dict) -> dict:
    why = [{"n": i, "text": x.text} | ({"cite": c} if (c := cite.of(x)) else {})
           for i, x in enumerate([x for x in r.rationale if x.type != "inference"], start=1)]
    inferences = [x for x in r.rationale if x.type == "inference"]
    verified = list(dict.fromkeys(
        (src.docs.get(x.source.task_id) or {}).get("answer", {}).get("entity_id") for x in r.rationale
        if x.type == "finding" and (src.docs.get(x.source.task_id) or {}).get("agent") == "live_system_verifier"))
    checks = {"verified_against": [v for v in verified if v],
              "policies": [{"policy_id": p.policy_id, "version": p.version, "result": p.result} for p in state.policy.results
                           if p.req_id == r.req_id and p.result != PolicyResult.not_applicable]}
    head = {"req_id": r.req_id, "title": r.title or r.statement.rstrip(".")}
    if kind == "brd":
        body = {"statement": r.statement, "type": r.type, "audience": r.audience, "goal": r.goal, "user_need": r.user_need,
                "criticality": r.criticality, "tracked_in": r.fields.get("tracked_in")}
    else:
        body = {"summary": r.statement,
                "details": " · ".join(filter(None, [details_text(r.fields), *_coverage(r, src, cite)])), "type": "NFR" if r.req_id.startswith("NFR") else "FR",
                "acceptance_criteria": r.acceptance_criteria, "acceptance_source": r.acceptance_source, "estimate": None,
                "criticality": r.criticality,
                "tracked_in": r.fields.get("tracked_in")}
    return head | body | {"why": why, "conclusion": inferences[-1].text if inferences else None, "checks": checks,
                          "marks": _marks(r, state, src, cite, unverified), "unverified": r.req_id in unverified}


def _decisions(state, intake: s.Intake, src, kind: str) -> list[dict]:
    earlier = (src.previous.get(kind) or {}).get("decisions_in_review", [])
    comments = {f.feedback_id: f.comment for f in intake.feedback}
    new = [{"feedback_id": r.feedback_id, "round": intake.round - 1, "comment": comments.get(r.feedback_id, ""), "by_role": src.feedback_role,
            "req_ids": r.req_ids, "how": r.how} for r in state.accounting.feedback_resolution if r.status == "addressed"]
    return earlier + new


def build(kind: str, state, intake: s.Intake, src, *, policies, version, generated_at: datetime, approval: s.Approval | None = None,
          closed: s.Closed | None = None, open_items: s.OpenItems | None = None) -> dict:
    reqs = state.requirements
    cite = Citations(reqs, intake, src, policies)
    context: dict[str, list[dict]] = {}  # the BRD's framing sections, from the drafter's context notes
    for out in state.drafted.values():
        for n in out.context_notes:
            cite._part(n.part_id, n.quote, src)
            entry = {"quote": n.quote, "cite": cite.ref.get(("part", n.part_id))}
            if entry not in context.setdefault(n.section, []):
                context[n.section].append(entry)
    unverified = {u.req_id: u.reasons for u in state.checks.unverified}
    requirements = [_requirement(kind, r, state, src, cite, unverified) for r in reqs]
    by_crit: dict[str, int] = {}
    for r in reqs:
        by_crit[r.criticality or "unset"] = by_crit.get(r.criticality or "unset", 0) + 1
    open_ = set(state.fixes.critic_notes) if state.fixes else set()
    findings = (state.critics.model_findings + state.critics.rule_findings) if state.critics else []
    notes = [{"note": f.note, "req_ids": f.req_ids or []} for f in sorted(findings, key=lambda f: f.finding_id)
             if f.finding_id in open_ and not f.req_id and f.note]
    sources = cite.sources
    facts = intake.case_facts
    status = DocStatus.approved if approval else DocStatus.closed_not_approved if closed else DocStatus.draft
    doc = {"doc": kind, "doc_id": ids.doc_id(kind, intake.case_id), "case_id": intake.case_id,
           "title": " for ".join(filter(None, [facts.product_area, facts.company])) or intake.case_id,
           "version": version, "round": intake.round, "status": status, "generated_at": generated_at.isoformat().replace("+00:00", "Z"),
           "content_sha256": "", "approval": approval.model_dump(mode="json") if approval else None}
    if closed:
        doc |= {"closed": closed.model_dump(mode="json"), "open_items": open_items.model_dump(mode="json") if open_items else None}
    doc |= {"summary": {"requirements": len(reqs), "by_criticality": by_crit, "open_questions": len(src.questions),
                        "marks": sum(len(r["marks"]) for r in requirements), "pending_estimates": len(reqs), "sources": sources},
            "requirements": requirements, **({"context": context} if kind == "brd" and context else {}),
            "open_questions": [{"id": f"Q{i}", "question_id": q.question_id, "question": q.triggered_by.quote,
                                "cite": cite.ref.get(("part", q.triggered_by.part_id))} for i, q in enumerate(src.questions, start=1)],
            "review_notes": notes, "decisions_in_review": _decisions(state, intake, src, kind), "evidence": cite.evidence}
    doc["content_sha256"] = content_hash(doc)
    (s.BRD if kind == "brd" else s.ERD).model_validate(doc)
    return json.loads(json.dumps(doc, default=str))
