"""K7 Guardrails check (consolidation-layer-spec.md K7; architecture-overview.md §5.5).

Every text field of every requirement (statement, title, audience, goal, user need, acceptance criteria, the ERD details,
every rationale step's text and quote) and every text that goes into the review pack is sent to the Guardrails Service
in one batched call. Findings are sorted into stopping classes and others. `insider_information` is judged against the
audience: it stops text of the customer-facing BRD, but not the engineering-only text of the ERD or the internal review
pack. A finding the class owner allowed (§4) doesn't stop again; the allow covers that text only (its field and hash), so
a new finding of the class in another field, or the same field after its text changed, stops again. If the service is unavailable the round fails
(tool_unavailable): nothing is released unchecked. Then code escapes text for the channels it is shown in (`escape`)."""
import hashlib
import html

from reqagent.consolidation import Failed
from reqagent.consolidation import schemas as s
from reqagent.consolidation.render.json_doc import details_text
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode, StoppingClass
from reqagent.guardrails.service import EMAIL, _phones

BRD, ERD, PACK = "customer_facing_brd", "engineering_erd", "review_pack"


def texts(reqs: list[s.Requirement], *, questions=(), notes=()) -> list[tuple[s.TextToCheck, str]]:
    """(text, audience) for every text to publish. `questions` and `notes` are (id, text) pairs of the review pack."""
    out = []
    add = lambda owner, field, text, audience: text and out.append((s.TextToCheck(text_id=f"{owner}.{field}", text=text), audience))  # noqa: E731
    for r in reqs:
        for field in ("statement", "title", "audience", "goal", "user_need"):
            add(r.req_id, field, getattr(r, field), BRD)
        for i, c in enumerate(r.acceptance_criteria, start=1):
            add(r.req_id, f"acceptance_criteria.{i}", c, ERD)
        add(r.req_id, "details", details_text(r.fields), ERD)
        for x in r.rationale:
            add(r.req_id, f"rationale.{x.n}.text", x.text, BRD)
            add(r.req_id, f"rationale.{x.n}.quote", x.source and x.source.quote, BRD)
    for owner, text in [*questions, *notes]:
        add(owner, "text", text, PACK)
    return out


def request(checked: list, *, case_classification: str) -> s.GuardrailsCheckInput:
    return s.GuardrailsCheckInput(call="guardrails.check", texts=[t for t, _ in checked], stopping_classes=list(StoppingClass),
                                  case_classification=case_classification, audience=BRD)


def _chars(text: str, cls: str) -> str | None:
    if cls == StoppingClass.personal_data:
        found = EMAIL.search(text)
        if found:
            return f"{found.start()}-{found.end()}"
        phone = next(iter(_phones(text)), None)
        if phone:
            return f"{text.index(phone)}-{text.index(phone) + len(phone)}"
    return None


def check(checked: list, *, check_output, config, round_: int, allowed=()) -> s.GuardrailsCheckResult:
    try:
        found = check_output([t.text for t, _ in checked])
    except Exception as e:  # noqa: BLE001 - nothing is released unchecked (§10)
        raise Failed(ReasonCode.tool_unavailable, f"the Guardrails Service did not answer: {type(e).__name__}") from e
    ok = {(a.req_id, a.class_, a.field, a.text_sha256) for a in allowed}
    stopping, other = [], []
    for n, f in enumerate(sorted(found, key=lambda f: f.text_index), start=1):
        text, audience = checked[f.text_index]
        owner, field = text.text_id.split(".", 1)
        location = {"field": field} | ({"chars": c} if (c := _chars(text.text, f.stopping_class)) else {})
        finding = m.Finding(finding_id=f"gr-r{round_}-{n:02d}", **{"class": f.stopping_class}, req_id=owner, location=location)
        if (owner, f.stopping_class, field, _sha(text.text)) in ok or (f.stopping_class == StoppingClass.insider_information and audience != BRD):
            other.append(finding)
        else:
            stopping.append(finding)
    channels = list(dict.fromkeys(c["type"] for c in config.channels.get("review", []) if c["type"] != "inbox"))
    return s.GuardrailsCheckResult(verdict="stop" if stopping else "pass", stopping_findings=stopping, other_findings=other,
                                   escaped_for=channels)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def allow(finding: m.Finding, checked: list, *, reason: str) -> s.AllowedFinding:
    """The owner's `allow` for this finding: the field and the hash of the text it was found in."""
    field = finding.location.get("field")
    text = next((t.text for t, _ in checked if t.text_id == f"{finding.req_id}.{field}"), "")
    return s.AllowedFinding(finding_id=finding.finding_id, **{"class": finding.class_}, req_id=finding.req_id, reason=reason,
                            field=field, text_sha256=_sha(text))


def escape(text: str, channel: str) -> str:
    """Text as a channel shows it: no links, mentions or markup from model-written text (§1 rules)."""
    if channel == "slack":  # Slack's own escaping: these three characters start links, mentions and entities
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return html.escape(text, quote=False)
