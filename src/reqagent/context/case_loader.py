"""Case loader (context-layer-spec.md C1; plan Task 7.1). Rule-based. Turns the ingestion layer's package into case
memory: reads the manifest, then each accepted file's record, and stores the case record and every part unchanged.
A new case is created; an existing one is extended, and parts already stored are skipped. In a revision round it turns
the reviewer's feedback points into `review_comment` parts, each checked by the Guardrails Service first (§7.2); a comment
with personal data in it is stored and shown to the Brain masked (the reviewer's own feedback record keeps it as written)."""
import json
import re

from reqagent.context import schemas as s
from reqagent.core import messages as m
from reqagent.guardrails.service import EMAIL, _phones
from reqagent.ingestion.schemas import FileRecord, Manifest

STUB = "[quarantined: content withheld from agents]"


def _duration(seconds: int | None) -> str | None:
    return f"{seconds // 60}:{seconds % 60:02d}" if seconds else None


def load(event: m.PackageIngested, *, objects, memory, release: str) -> s.CaseLoaded:
    man = Manifest.model_validate_json(objects.get(event.manifest_key))
    if (man.case_id, man.package_id) != (event.case_id, event.package_id):
        raise ValueError(f"manifest {event.manifest_key} is for another case or package")
    accepted = [f for f in man.files if f.status == "accepted"]
    parts, files = [], []
    for f in accepted:
        record = FileRecord.model_validate_json(objects.get(man.storage + f.record_key))
        files.append(s.BriefFile(file=record.file_name, kind=record.extraction.adapter.split("@")[0], parts=len(record.parts),
                                 duration=_duration(record.coverage.expected) if record.coverage.unit == "seconds" else None))
        for p in record.parts:
            parts.append(s.StoredPart.model_validate(p.model_dump(mode="json") | {"source": record.file_name})
                         .with_policy(man.header.model_policy))
    case = memory.get_case(event.case_id)
    new = case is None
    if new:
        case = s.StoredCase(case_id=event.case_id, created_from=event.package_id, classification=man.header.classification,
                            metadata=man.header.metadata, packages=[], l6_version=release)
    if event.package_id not in case.packages:
        case = case.model_copy(update={"packages": case.packages + [event.package_id], "files": case.files + files})
    added = memory.put_parts(event.case_id, event.package_id, parts)
    memory.put_case(case)
    return s.CaseLoaded(event="case.loaded", case_id=event.case_id, package_id=event.package_id, new_case=new, parts_added=added,
                        parts_quarantined=sum(p.quarantined for p in parts), files=[f.file_name for f in accepted])


def mask(text: str, names=()) -> str:
    """Emails, phone numbers and known people's names replaced by placeholders, with the Guardrails Service's own patterns."""
    # ponytail: placeholders, not vault tokens (the layer's Guardrails has no token vault); tokenise if reviewers need them back
    text = EMAIL.sub("<EMAIL>", text)
    for phone in _phones(text):
        text = text.replace(phone, "<PHONE>")
    for name in sorted(names, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(name)}\b", "<PERSON>", text, flags=re.I)
    return text


def load_feedback(cmd: m.ContextRevise, *, objects, memory, check_content, names=()) -> s.CaseLoaded:
    """The feedback points named in the command, as `review_comment` parts with the feedback ID as part ID, the
    reviewer's role as speaker and the review as source. A comment the Guardrails Service stops is quarantined; personal data
    it finds is masked (`names`: the people it knows by name)."""
    review = json.loads(objects.get(cmd.feedback_key))
    points = [f for f in review["feedback"] if f["feedback_id"] in cmd.feedback_ids]
    role, source = review.get("role", "reviewer"), review.get("review_id", cmd.feedback_key)
    parts = []
    for f in points:
        found = check_content(f["comment"])
        stop = bool(found["injection"] or found["jailbreak"] or found["malicious_payload"])
        flags = (["injection_suspected"] if found["injection"] or found["jailbreak"] else []) + \
                (["malicious_payload"] if found["malicious_payload"] else [])
        text = mask(f["comment"], names) if found["personal_data"] else f["comment"]
        flags += ["pii_masked"] if text != f["comment"] else []
        shown = STUB if stop else text
        tag = f'<part id="{f["feedback_id"]}" kind="review_comment" source="{source}" speaker="{role}">\n{shown}\n</part>'
        parts.append(s.StoredPart(part_id=f["feedback_id"], kind="review_comment", source=source, text=text,
                                  llm_content=[{"type": "text", "text": tag}], speaker={"label": role, "role": role},
                                  flags=flags))
    memory.put_feedback(cmd.case_id, source, points)
    added = memory.put_parts(cmd.case_id, None, parts)
    return s.CaseLoaded(event="case.loaded", case_id=cmd.case_id, package_id=None, new_case=False, parts_added=added,
                        parts_quarantined=sum(p.quarantined for p in parts), files=[source])
