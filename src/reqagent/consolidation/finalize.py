"""Closing a case: consolidation.finalize (consolidation-layer-spec.md §6; architecture-overview.md §4.9; D31).

The final version is produced as it stands. No model step runs: nothing is re-drafted, re-checked by critics or judged
again, and the Policy Agent isn't started. K1 loads the basis versions and their review pack; K9 copies them as the
final versions with status closed_not_approved, the closing (by role, reason, round) and every open item, and renders
the final Markdown and PDF with the CLOSED, NOT APPROVED watermark; K7 runs on the final texts (they already passed, so
nothing stops here); K10 writes the final review pack for the archive; K11 reports with final: true.

The core consolidation.completed needs a provenance index and an open-item count, which the spec's final example
leaves out: the requirements are those of the basis version, so its provenance index is named, and open items are
counted as in every round (open questions and unverified requirements)."""
import json

from reqagent.consolidation import Failed, completion
from reqagent.consolidation import schemas as s
from reqagent.consolidation.render import json_doc, markdown, pdf
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import DocStatus, ReasonCode

HEADER = ["doc", "doc_id", "case_id", "title", "version", "round", "status", "generated_at", "content_sha256", "approval",
          "closed", "open_items"]


def _get(objects, key: str, what: str) -> dict:
    if not objects.exists(key):
        raise Failed(ReasonCode.internal_error, f"{what} {key} is missing")
    return json.loads(objects.get(key))


def open_items(pack: dict) -> s.OpenItems:
    return s.OpenItems(open_questions=[q["question_id"] for q in pack["open_questions"]],
                       feedback_not_addressed=[f["feedback_id"] for f in pack["feedback_resolution"] if f["status"] == "not_addressed"],
                       policy_marks=list(dict.fromkeys(p["req_id"] for p in pack["policy_marks"])),
                       unverified=[u["req_id"] for u in pack["unverified"]],
                       critic_notes=sorted(n["finding_id"] for n in pack["critic_notes"]), pending_estimates=pack["pending_estimates"])


def final_doc(basis: dict, cmd: m.ConsolidationFinalize, items: s.OpenItems, at) -> dict:
    doc = basis | {"version": "final", "status": DocStatus.closed_not_approved.value, "approval": None,
                   "generated_at": at.isoformat().replace("+00:00", "Z"),
                   "closed": {"by_role": cmd.closed_by.role, "reason": cmd.reason, "at_round": cmd.round},
                   "open_items": items.model_dump()}
    doc = {k: doc[k] for k in HEADER} | {k: v for k, v in doc.items() if k not in HEADER}
    doc["content_sha256"] = json_doc.content_hash(doc)
    (s.BRD if doc["doc"] == "brd" else s.ERD).model_validate(doc)
    return doc


def finalize(cmd: m.ConsolidationFinalize, *, objects, check_output, box, clock) -> m.ConsolidationCompleted:
    case_id = cmd.case_id
    with box("intake", input_={"basis": [b.key for b in cmd.basis]}) as rec:
        basis = {b.kind: _get(objects, b.key, "the basis version") for b in cmd.basis}
        if sorted(basis) != ["brd", "erd"]:
            raise Failed(ReasonCode.internal_error, f"the basis names {sorted(basis)}, not the BRD and the ERD")
        version = basis["brd"]["version"]
        pack = _get(objects, ids.review_pack_key(case_id, version), "the basis review pack")
        rec.output = {"version": version}
    items = open_items(pack)
    with box("document_builder", input_={"version": version}) as rec:
        docs = {k: final_doc(d, cmd, items, clock()) for k, d in basis.items()}
        rec.output = {k: d["content_sha256"] for k, d in docs.items()}
    with box("guardrails_check", input_={"texts": "final"}) as rec:  # escaping only: these texts already passed (§6)
        texts = [x for d in docs.values() for r in d["requirements"] for x in (r.get("statement") or r.get("summary"), r.get("goal"))
                 if x] + [w["text"] for d in docs.values() for r in d["requirements"] for w in r["why"]]
        try:
            rec.checks = {"findings": len(check_output(texts))}
        except Exception as e:  # noqa: BLE001 - nothing is released unchecked
            raise Failed(ReasonCode.tool_unavailable, f"the Guardrails Service did not answer: {type(e).__name__}") from e
        for k, d in docs.items():
            md = markdown.render(d)
            objects.put(ids.output_key(case_id, k, "final", "json"), json.dumps(d, indent=2, ensure_ascii=False).encode(), write_once=False)
            objects.put(ids.output_key(case_id, k, "final", "md"), md.encode(), write_once=False)
            objects.put(ids.output_key(case_id, k, "final", "pdf"), pdf.render(md, d), write_once=False)
    with box("provenance", input_={"version": version}) as rec:
        final_pack = s.ReviewPack.model_validate(pack | {"review_pack_version": "final", "round": cmd.round})
        objects.put(ids.review_pack_key(case_id, "final"), final_pack.model_dump_json(by_alias=True, indent=2).encode(), write_once=False)
        rec.output = {"review_pack_key": ids.review_pack_key(case_id, "final")}
    with box("completion", input_={}) as rec:
        flags = [m.PolicyFlag(req_id=p["req_id"], policy_id=p["policy_id"], mark="does_not_match_policy") for p in pack["policy_marks"]]
        rec.output = completion.completed(case_id=case_id, run_id=None, version="final", docs=docs, final=True,
                                          open_items=len(items.open_questions) + len(items.unverified), policy_flags=flags,
                                          usage={"llm_calls": 0, "guardrails_calls": 1}, finished_at=clock(), provenance_version=version)
    return rec.output
