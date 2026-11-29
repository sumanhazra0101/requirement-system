"""Write one case's results to outputs/<case_id>/, and check every input and output against its spec schema.

    outputs/<case_id>/
      README.md                     what went in, what came out, and the checks
      documents/<kind>-v<n>.{json,md,pdf}   every published version of the BRD and ERD
      review/                       review packs, provenance, the review records
      archive/                      the case archive, as written once (manifest, every version, reviews)
      run/case.json                 case, runs, tasks, failures, state changes (IDs and statuses only)
      run/events.jsonl              the orchestrator's event log (content was never logged)
      run/metrics.{md,json}         latency, model calls, tokens, cost and failures per step
      run/flow.md                   the messages logged, arrow by arrow, against the master sequence diagram
      run/reasoning.md              each model step's checked reasoning (structured mode), step by step; never evidence
      validation.md                 every message and document checked against its spec schema
"""
import json
import re
from pathlib import Path

from pydantic import ValidationError

from reqagent.core.envelope import Envelope
from reqagent.core.schema_registry import REGISTRY, load_all
from reqagent.stores import records as rec

ROOT = Path(__file__).resolve().parents[2]
DIAGRAM = ROOT / "docs" / "img" / "architecture-orchestrator.mmd"
REDACTED = {"agent_tasks", "agent_task", "evidence", "more_evidence", "llm_content", "inputs", "policies", "comment",
            "close_reason", "detail", "reason"}  # emptied before logging on purpose (orchestrator/graph.py)


def _dump(value) -> str:
    return json.dumps(value, indent=2, default=str, ensure_ascii=False)


def _problems(schema: str, data: dict, tolerate=()) -> list[str]:
    """Validation errors of `data` against a registered schema, ignoring fields emptied on purpose."""
    reg = REGISTRY.get(schema)
    if reg is None:
        return [f"no schema registered as {schema}"]
    try:
        reg.model.model_validate(data)
        return []
    except ValidationError as e:
        return [f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()
                if not set(map(str, err["loc"])) & set(tolerate)]


def master_arrows() -> list[tuple[int, str, str, str]]:
    names, arrows = {}, []
    for line in DIAGRAM.read_text().splitlines():
        if m := re.match(r"\s*participant\s+(\w+)\s+as\s+(.+)", line):
            names[m[1]] = m[2].strip()
        elif m := re.match(r"\s*(\w+)->>(\w+):\s*([\w.]+)", line):
            arrows.append((len(arrows) + 1, names.get(m[1], m[1]), names.get(m[2], m[2]), m[3]))
    return arrows


def write_outputs(system, case_id: str, out: str | Path = "outputs", inputs: dict | None = None) -> Path:
    from reqagent.observability.metrics import case_metrics, table
    from reqagent.publishing.repository import Repository

    load_all()
    pool, objects, base = system.pool, system.objects, Path(out) / case_id
    for sub in ("documents", "review", "archive", "run"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    events = rec.events_since(pool, case_id, 0)
    checks: list[tuple[str, str, list[str]]] = []  # (what, schema, problems)

    # 1. every message that crossed a boundary, as logged (content fields were emptied on purpose)
    with open(base / "run" / "events.jsonl", "w") as f:
        for e in events:
            f.write(json.dumps({"seq": e["seq"], "type": e["type"], "envelope": e["envelope"]}, default=str) + "\n")
            env = e["envelope"]
            try:
                Envelope.model_validate(env)
                checks.append((f"{e['type']} (#{e['seq']})", env["schema"], _problems(env["schema"], env["body"], REDACTED)))
            except ValidationError as err:
                checks.append((f"{e['type']} (#{e['seq']})", "envelope", [str(err.errors()[0]["msg"])]))

    # 2. every published version of the documents, in full
    repo, published = Repository(pool), []
    for record in repo.records(case_id):
        for v in record.versions:
            files = repo.files(record.doc_id, v.version)
            kind = record.doc_id.split("-", 1)[0]
            for rendition, key in files.items():
                ext = {"json": "json", "md": "md", "pdf": "pdf"}.get(rendition, rendition)
                path = base / "documents" / f"{kind}-v{v.version}.{ext}"
                path.write_bytes(objects.get(key))
                if ext == "json":
                    checks.append((path.name, f"reqagent.{kind}/1.0", _problems(f"reqagent.{kind}/1.0", json.loads(path.read_text()))))
            published.append((kind, v.version, str(v.status), v.content_sha256))

    # 3. review packs, provenance, review records, the archive manifest
    for e in events:
        body = e["envelope"]["body"]
        for field in ("review_pack_key", "provenance_key"):
            if key := body.get(field):
                (base / "review" / Path(key).name).write_bytes(objects.get(key))
        if e["type"] == "archive.written" and (prefix := body.get("archive_key")):  # the whole archive, as written once
            for key in objects.list(prefix):
                path = base / "archive" / key[len(prefix):]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(objects.get(key))
    for review in system.review.reviews(case_id) if hasattr(system.review, "reviews") else []:
        (base / "review" / f"{review.review_id}.json").write_text(_dump(review.model_dump(mode="json")))

    # 4. the run: records, metrics, and the flow against the master diagram
    (base / "run" / "case.json").write_text(_dump({
        "case": rec.get_case(pool, case_id), "runs": rec.runs_for_case(pool, case_id), "tasks": rec.tasks_for_case(pool, case_id),
        "failures": rec.failures(pool, case_id), "transitions": rec.transitions(pool, case_id)}))
    metrics = case_metrics(pool, case_id)
    (base / "run" / "metrics.json").write_text(_dump(metrics))
    (base / "run" / "metrics.md").write_text("```\n" + table(metrics) + "\n```\n")
    logged = {e["type"] for e in events}
    flow = ["| # | From | To | Message | Logged |", "| --- | --- | --- | --- | --- |"]
    flow += [f"| {n} | {a} | {b} | {msg} | {'yes' if msg in logged else '-'} |" for n, a, b, msg in master_arrows()]
    known = {msg for *_, msg in master_arrows()}
    extra = sorted(t for t in logged if t not in known)
    (base / "run" / "flow.md").write_text(f"# Flow of {case_id} against the master sequence diagram\n\n" + "\n".join(flow)
                                          + f"\n\nMessages not in the master diagram: {', '.join(extra) or 'none'}\n")

    reasoning = [f"# Reasoning of {case_id}, step by step", "",
                 "Model steps in `structured` mode write numbered thoughts that name their inputs; code checks the references, "
                 "the quoted words and that the conclusion agrees with the answer. The reasoning is stored with the step and "
                 "feeds the rationale, but is never used as evidence.", ""]
    for step in rec.steps_for_case(pool, case_id):
        if step.get("reasoning") not in (None, {}, []):
            reasoning += [f"## {step['component']} (round {step['round']}, {step['status']})", "", "```json",
                          _dump(step["reasoning"]), "```", ""]
    (base / "run" / "reasoning.md").write_text("\n".join(reasoning))

    # 5. the validation report and the summary
    bad = [c for c in checks if c[2]]
    lines = [f"# Input and output checks for {case_id}", "",
             f"{len(checks)} checked, {len(bad)} with problems. Messages are checked as logged: the orchestrator empties "
             f"content fields before logging ({', '.join(sorted(REDACTED))}), so only those may be empty.", "",
             "| What | Schema | Result |", "| --- | --- | --- |"]
    lines += [f"| {what} | `{schema}` | {'ok' if not probs else '; '.join(probs[:3])} |" for what, schema, probs in checks]
    (base / "validation.md").write_text("\n".join(lines) + "\n")
    case = rec.get_case(pool, case_id)
    summary = [f"# {case_id}: run output", "", f"- **End state:** {case['state'] if case else 'no case'}",
               f"- **Messages logged:** {len(events)}; master arrows exercised: "
               f"{sum(msg in logged for *_, msg in master_arrows())} of {len(master_arrows())}",
               f"- **Checks:** {len(checks) - len(bad)} of {len(checks)} messages and documents valid against their spec schemas "
               f"(`validation.md`)",
               f"- **Failures recorded:** {len(rec.failures(pool, case_id))} (`run/case.json`)", "",
               "## Published versions", "", "| Document | Version | Status | Content hash |", "| --- | --- | --- | --- |"]
    summary += [f"| {k.upper()} | {v} | {st} | `{(h or '')[:16]}…` |" for k, v, st, h in published]
    if inputs:
        summary += ["", "## Input", "", "```", _dump(inputs), "```"]
    (base / "README.md").write_text("\n".join(summary) + "\n")
    return base
