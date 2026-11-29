"""K9 Markdown of the BRD and the ERD (consolidation-layer-spec.md K9: Markdown BRD, Markdown ERD, rendering rules).

Rendered from the canonical JSON only, by a fixed template (plain Python: Jinja2 isn't a dependency of the project).
Plain Markdown: no raw HTML, every text from the JSON escaped, quotes shown exactly in quotation marks, people by
organisation and role. A draft or closed version carries its status in the header."""
import re
from datetime import datetime

SPECIAL = re.compile(r"([\\`*_\[\]<|])")
BRD_HOW = ("Each requirement says what is needed and **why**. Every reason under *Why* comes only from the evidence it cites; "
           "nothing in it is new information. *Checks* show what was verified against live systems and policies. *Marks* show "
           "where a requirement doesn't match a policy, rests on something unconfirmed, or is incomplete. Evidence references "
           "(E for case material, F for findings, P for policies) are listed at the end.")
ERD_HOW = ("Each requirement gives what engineering must build, how it will be accepted, and **why** it exists. *Why* cites only "
           "the evidence listed at the end. Estimates are left empty on purpose: they come from engineering, never from the case "
           "material.")
RESULT = {"matches_policy": "matches", "does_not_match_policy": "**does not match**", "not_applicable": "not applicable"}


def esc(text) -> str:
    return SPECIAL.sub(r"\\\1", " ".join(str(text).split())) if text is not None else ""


def _cite(c: str | None) -> str:
    return f" [{c}]" if c else ""


def _role(role: str | None) -> str:
    return (role or "").replace("_", " ").capitalize()


def _status(doc: dict) -> str:
    if doc["status"] == "approved":
        a = doc["approval"]
        when = datetime.fromisoformat(a["approved_at"].replace("Z", "+00:00")).strftime("%d %b %Y, %H:%M UTC")
        return f"**Status: APPROVED** by {esc(_role(a['approved_by_role']))} in round {a['round']}, {when}"
    if doc["status"] == "closed_not_approved":
        return "**Status: CLOSED, NOT APPROVED**"
    return "**Status: DRAFT, awaiting review**"


def _header(doc: dict, name: str) -> list[str]:
    at = datetime.fromisoformat(doc["generated_at"].replace("Z", "+00:00")).strftime("%d %b %Y, %H:%M UTC")
    return [f"# {name}: {esc(doc['title'])}", "",
            f"**Case** {esc(doc['case_id'])} · **Document** {esc(doc['doc_id'])} · **Version** {doc['version']} · **Round** {doc['round']}  ",
            f"{_status(doc)} · Generated {at}  ", f"**Content hash** sha256:{esc(doc['content_sha256'])}", ""]


def _table(rows: list[tuple[str, str]]) -> list[str]:
    return ["| | |", "| --- | --- |", *(f"| {a} | {b} |" for a, b in rows), ""]


def _criticality(c: str | None, long: bool) -> str:
    return esc(c).capitalize() if c else ("Not set (no source states it)" if long else "Not set")


def _why(r: dict) -> list[str]:
    out = ["**Why**", "", *(f"{w['n']}. {esc(w['text'])}{_cite(w.get('cite'))}" for w in r["why"]), ""]
    return out + ([f"**Therefore:** {esc(r['conclusion'])}", ""] if r.get("conclusion") else [])


def _checks(r: dict) -> list[str]:
    lines = [f"- Verified against ticket {esc(v)}" for v in r["checks"]["verified_against"]] or ["- Not verified against a live system"]
    lines += [f"- Policy {esc(p['policy_id'])} v{esc(p['version'])}: {RESULT[p['result']]}" for p in r["checks"]["policies"]]
    return ["**Checks**", "", *lines, ""]


def _marks(r: dict) -> list[str]:
    if not r["marks"]:
        return []
    return ["**Marks**", "", *(f"- ⚠ **{esc(x['mark'])}:** {esc(x.get('detail'))}{_cite(x.get('cite'))}" for x in r["marks"]), ""]


def _summary(doc: dict) -> list[str]:
    s, reqs = doc["summary"], doc["requirements"]
    crit = ", ".join(f"{n} high criticality" if k == "high" else f"{n} not yet set" if k == "unset" else f"{n} {esc(k)}"
                     for k, n in s["by_criticality"].items())
    on = sorted({r["req_id"] for r in reqs if r["marks"]})
    marks = f"{s['marks']}, all on {on[0]}" if len(on) == 1 else f"{s['marks']}, on {', '.join(on)}" if on else "0"
    return _table([("Requirements", f"{s['requirements']} ({crit})" if crit else str(s["requirements"])),
                   ("Open questions", str(s["open_questions"])), ("Marks", marks),
                   ("Estimates pending", f"{s['pending_estimates']} (from engineering)"),
                   ("Sources", " · ".join(esc(x) for x in s["sources"]))])


def _raised(doc: dict, cite: str | None) -> str:
    e = doc["evidence"].get(cite or "", {})
    who = (e.get("speaker") or "").split(" (")[0]
    where = f"{who}, on the call" if who and e.get("kind") == "call" else who or e.get("where", "")
    return f"{esc(where)}{_cite(cite)}"


def _tail(doc: dict) -> list[str]:
    out = []
    if doc["decisions_in_review"]:
        out += ["## Decisions made in review", "", "| Round | Decision | By | Applied to | How |", "| --- | --- | --- | --- | --- |",
                *(f"| {d['round']} | \"{esc(d['comment'])}\" | {esc(_role(d['by_role']))} | {esc(', '.join(d['req_ids']))} | {esc(d['how'])} |"
                  for d in doc["decisions_in_review"]), ""]
    out += ["## Evidence and sources", "", "| Ref | Where | Quote |", "| --- | --- | --- |"]
    for ref, e in doc["evidence"].items():
        where = esc(e["where"]) + (f" — {esc(e['speaker'])}" if e.get("speaker") else "")
        out.append(f"| {ref} | {where} | \"{esc(e['quote'])}\" |")
    return out


SECTIONS = {"background": "Background", "scope": "Scope", "out_of_scope": "Out of scope", "constraint": "Constraints",
            "dependency": "Dependencies"}


def _context(doc: dict) -> list[str]:
    """What frames the requirements, quoted from the case: background, scope, out of scope, constraints, dependencies."""
    out = []
    for key, title in SECTIONS.items():
        if notes := (doc.get("context") or {}).get(key):
            out += [f"## {title}", "", *(f"> {esc(n['quote'])}{_cite(n.get('cite'))}\n" for n in notes), ""]
    return out


def _brd(doc: dict) -> list[str]:
    out = _header(doc, "Business Requirements Document") + ["## How to read this document", "", BRD_HOW, "", "## Summary", ""]
    out += _summary(doc) + _context(doc) + ["## Requirements", ""]
    for r in doc["requirements"]:
        rows = [(label, esc(r[key])) for label, key in (("Audience", "audience"), ("Goal", "goal"), ("User need", "user_need")) if r.get(key)]
        rows += [("Criticality", _criticality(r["criticality"], True))] + ([("Tracked in", esc(r["tracked_in"]))] if r["tracked_in"] else [])
        out += [f"### {esc(r['req_id'])}: {esc(r['title'])}", "", f"> {esc(r['statement'])}", ""] + _table(rows)
        out += _why(r) + _checks(r) + _marks(r)
    if doc["open_questions"]:
        out += ["## Open questions", "", "| # | Question | Raised |", "| --- | --- | --- |",
                *(f"| {q['id']} | {esc(q['question'])} | {_raised(doc, q.get('cite'))} |" for q in doc["open_questions"]), ""]
    if doc["review_notes"]:
        out += ["## Notes from the checks", "", *(f"- {esc(n['note'])}" for n in doc["review_notes"]), ""]
    return out + _tail(doc)


NUMBERS = dict(enumerate(["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]))
OPEN_ITEM = {"No acceptance criteria": "acceptance criteria", "Unverified": "verification", "Does not match policy": "the policy mark",
             "Policy unchecked": "the policy check"}
CITE = re.compile(r"\\\[([EFP]\d+)\\\]")


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + ", and " + items[-1]


def _erd_why(r: dict) -> str:
    """One line: every reason with its citation, in order (the decisions are under "Decisions made in review")."""
    return "**Why:** " + " ".join(f"{esc(w['text']).rstrip('.')}{_cite(w.get('cite'))}." for w in r["why"])


def _erd_marks(doc: dict, r: dict) -> str:
    def one(x):
        e = doc["evidence"].get(x.get("cite") or "", {})
        policy = f" {esc(e['policy_id'])}" if e.get("kind") == "policy" else ""
        return f"⚠ {esc(x['mark'])}{policy}{_cite(x.get('cite'))}"
    return "**Marks:** " + " · ".join(one(x) for x in r["marks"])


def _erd(doc: dict) -> list[str]:
    reqs = doc["requirements"]
    kinds = {"FR": sum(r["type"] == "FR" for r in reqs), "NFR": sum(r["type"] == "NFR" for r in reqs)}
    with_ac = [r for r in reqs if r["acceptance_criteria"]]
    none = [r for r in reqs if not r["acceptance_criteria"]]
    why_none = next((x["detail"] for r in none for x in r["marks"] if x["mark"] == "No acceptance criteria" and x.get("detail")), None)
    without = (f" ({', '.join(r['req_id'] for r in none)} {'has' if len(none) == 1 else 'have'} none"
               + (f": {esc(why_none[:1].lower() + why_none[1:].rstrip('.'))})" if why_none else ")")) if none else ""
    out = _header(doc, "Engineering Requirements Document") + ["## How to read this document", "", ERD_HOW, "", "## Summary", ""]
    out += _table([("Requirements", ", ".join(f"{n} {'functional' if k == 'FR' else 'non-functional'}" for k, n in kinds.items() if n) or "0"),
                   ("With acceptance criteria", f"{len(with_ac)} of {len(reqs)}{without}"),
                   ("Estimates pending", ", ".join(r["req_id"] for r in reqs if r["estimate"] is None) or "none"),
                   ("Tracked in tickets", " · ".join(f"{r['req_id']} → {esc(r['tracked_in'])}" for r in reqs if r["tracked_in"]) or "none")])
    out += ["## Requirements", ""]
    for r in reqs:
        out += [f"### {esc(r['req_id'])}: {esc(r['title'])}", ""]
        out += _table([("Type", r["type"]), ("Details", CITE.sub(r"[\1]", esc(r["details"])) or "none"),
                       ("Criticality", _criticality(r["criticality"], False)), ("Estimate", "Pending (engineering)")])
        heading = "**Acceptance criteria**" + (" (proposed from the evidence, to confirm with the requirement owner)"
                                               if r.get("acceptance_source") == "proposed" else "")
        out += ([heading, "", *(f"- {esc(c)}" for c in r["acceptance_criteria"]), ""] if r["acceptance_criteria"]
                else ["**Acceptance criteria:** none yet (no source states the expected behaviour).", ""])
        out += [_erd_why(r), ""] if r["why"] else []
        out += [_erd_marks(doc, r), ""] if r["marks"] else []
    items = [f"- {q['id']}: {esc(q['question'])}{_cite(q.get('cite'))}" for q in doc["open_questions"]]
    pending = [r["req_id"] for r in reqs if r["estimate"] is None]
    if pending:
        items.append(f"- Estimates for all {NUMBERS.get(len(pending), len(pending))} requirements." if len(pending) == len(reqs) > 1
                     else f"- Estimate{'s' if len(pending) > 1 else ''} for {', '.join(pending)}.")
    for r in reqs:
        open_ = [OPEN_ITEM[m] for m in OPEN_ITEM if any(x["mark"] == m for x in r["marks"]) or (m == "Unverified" and r["unverified"])]
        items += [f"- {r['req_id']}: {_and(open_)}."] if open_ else []
    return out + ["## Open items", "", *items, ""] + _tail(doc)


def render(doc: dict) -> str:
    return "\n".join(_brd(doc) if doc["doc"] == "brd" else _erd(doc)) + "\n"
