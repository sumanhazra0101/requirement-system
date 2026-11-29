"""Real BRD and ERD files in the case store, as consolidation leaves them: built by the consolidation layer's own document
builder from its worked example (round 1), with their Markdown and PDF, and the spec's review pack."""
import functools
import json
from datetime import datetime, timezone

from reqagent.consolidation.render import json_doc, markdown, pdf
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.review.schemas import review_key
from tests.consolidation import fixtures as fx

CASE = fx.CASE
AT = datetime(2026, 10, 16, 14, 2, 10, tzinfo=timezone.utc)
DECIDED_AT = "2026-10-17T11:30:00Z"


@functools.cache
def _round1(kind: str) -> str:
    intake, src = fx.round1_sources()
    return json.dumps(json_doc.build(kind, fx.round1_state(), intake, src, policies=fx.POLICIES, version=1, generated_at=AT))


def document(kind: str, version: int | str = 1, status: str = "draft", round_: int = 1) -> dict:
    doc = json.loads(_round1(kind)) | {"version": version, "round": round_, "status": status}
    doc["content_sha256"] = json_doc.content_hash(doc)
    return doc


def seed(objects, version: int | str = 1, status: str = "draft", round_: int = 1, case: str = CASE) -> list[m.Output]:
    """Write the BRD and ERD of one version (json, md, pdf) to the case store; returns them as consolidation names them."""
    out = []
    for kind in ("brd", "erd"):
        doc = document(kind, version, status, round_) | {"case_id": case}
        doc["content_sha256"] = json_doc.content_hash(doc)
        md = markdown.render(doc)
        keys = {fmt: ids.output_key(case, kind, version, fmt) for fmt in ("json", "md", "pdf")}
        objects.put(keys["json"], json.dumps(doc, indent=2).encode(), write_once=False)
        objects.put(keys["md"], md.encode(), write_once=False)
        objects.put(keys["pdf"], pdf.render(md, doc), write_once=False)
        out.append(m.Output(kind=kind, key=keys["json"], renditions={"md": keys["md"], "pdf": keys["pdf"]},
                            content_sha256=doc["content_sha256"]))
    return out


def seed_pack(objects, version: int | str = 1, case: str = CASE) -> str:
    key = ids.review_pack_key(case, version)
    objects.put(key, json.dumps(fx.spec("K10 Provenance and review pack#2") | {"case_id": case}).encode(), write_once=False)
    return key


def seed_approval(objects, round_: int = 1, case: str = CASE) -> None:
    """The review service's record of an approval, as it writes it to the case store."""
    review_id = f"rev-{case}-r{round_}"
    decided = m.ReviewDecided(event="review.decided", run_id=ids.run_id(case, 1), case_id=case, review_id=review_id, round=round_,
                              decision="approved", decided_by="u-rev-1", role="requirement_owner", channel="inbox",
                              decided_at=DECIDED_AT)
    objects.put(review_key(case, review_id), decided.model_dump_json().encode(), write_once=False)


def request(outputs: list[m.Output], mode: str = "draft", round_: int = 1, version: int | str | None = None,
            destinations=("document_repository",)) -> m.PublishRequest:
    version = version if version is not None else {"draft": round_, "approved": round_ + 1, "closed": "final"}[mode]
    return m.PublishRequest(command="publish.request", case_id=outputs[0].key.split("/")[1], round=round_, mode=mode,
                            documents=[m.DocumentToPublish(kind=o.kind, doc_id=ids.doc_id(o.kind, o.key.split("/")[1]), version=version,
                                                           key=o.key, renditions=o.renditions, content_sha256=o.content_sha256)
                                       for o in outputs],
                            destinations=list(destinations), classification="internal")
