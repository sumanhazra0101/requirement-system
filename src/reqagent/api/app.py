"""The backend API for the UI: sign-in, cases and their live flow, run metrics, documents, the case source viewer, the
review decision (with typed feedback and the revision plan preview), the Guardrails hold decision, traces and package
upload. It reads the shared records and the object store, and changes nothing itself except through the ingestion layer
(a new package), the review service (a decision) and the hold service (a hold decision); every such write goes in the
audit log.
Content (documents, step inputs and outputs, the review pack) goes only to people allowed to read it, and never into
logs or spans: handlers log IDs and exception types only."""
import copy
import json
import logging
import re
import threading
from pathlib import Path
from typing import Any, Protocol

import httpx
import yaml
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from psycopg.rows import dict_row

from reqagent.api import auth, flow, sse
from reqagent.api import schemas as s
from reqagent.api.auth import require_role
from reqagent.core import ids
from reqagent.core.settings import Settings
from reqagent.observability.jaeger_read import JaegerRead
from reqagent.observability.metrics import case_metrics
from reqagent.stores import records as rec

ROOT = Path(__file__).resolve().parents[3]

log = logging.getLogger("reqagent.api")
anyone = require_role()


class System(Protocol):
    """What the API needs from the composition root, reqagent.system.build_system()."""
    pool: Any
    config: Any
    runner: Any  # state(case_id), pending(case_id), submit(envelope)
    ingestion: Any  # ingest(submission, files), with emit -> runner.submit
    review: Any  # decide(review_id, by=, decision=, feedback=, confirm_plan=, close_reason=), preview_plan(review_id, feedback)
    holds: Any  # the hold service: requests(hold_id), decide_hold(hold_id, by, decisions); None (or absent) until wired
    objects: Any  # exists(key), get(key)


VERSION = re.compile(r"_(?:v(\d+)|(final))\.json$")
MEDIA = {"json": "application/json", "md": "text/markdown; charset=utf-8", "pdf": "application/pdf"}
REFUSED = [(PermissionError, 403), (LookupError, 404), (NotImplementedError, 501), (ValueError, 422)]


def _version(key: str) -> str:
    m = VERSION.search(key)
    return (m[1] or m[2]) if m else "1"


def create_app(system: System | None = None, *, settings: Settings | None = None, jaeger=None) -> FastAPI:
    settings = settings or Settings()
    if system is None:
        from reqagent.system import build_system
        system = build_system(settings)
    jaeger = jaeger or JaegerRead(settings.jaeger_url, timeout=3)
    pool = system.pool  # its tables, the audit one included, come from the migrations (build_system applies them)
    app = FastAPI(title="Requirement Analysis Agent API")
    app.state.system = system

    # --- helpers ----------------------------------------------------------------------------------------------
    def case_or_404(case_id: str) -> dict:
        case = rec.get_case(pool, case_id)
        if case is None:
            raise HTTPException(404, f"no case {case_id}")
        return case

    def pending(case_id: str) -> dict | None:
        p = system.runner.pending(case_id)
        return p if isinstance(p, dict) else None

    def summary(case: dict) -> s.CaseSummary:
        p = pending(case["case_id"])
        runs = rec.runs_for_case(pool, case["case_id"])
        if runs and runs[-1]["state"] == "failed":  # it stays at its step until a person resumes it: say it failed there
            case = case | {"state": f"failed (at {case['state']})"}
        return s.CaseSummary(**case, review_open=bool(p and p.get("kind") == "review"))

    def classification(case_id: str) -> str:
        """The case's classification, as the Gateway recorded it; restricted when unknown."""
        with pool.connection() as conn:
            row = conn.execute("""SELECT output->'header'->>'classification' FROM app.step_io
                                  WHERE case_id = %s AND component = 'ingestion.gateway' ORDER BY step_io_id DESC LIMIT 1""",
                               (case_id,)).fetchone()
        return (row and row[0]) or "restricted"

    def documents(case_id: str) -> list[s.Document]:
        """Every output consolidation reported, with the status the Publisher gave each version."""
        rounds = {r["run_id"]: r["round"] for r in rec.runs_for_case(pool, case_id)}
        found: dict[tuple[str, str], s.Document] = {}
        status: dict[tuple[str, str], str] = {}
        for e in rec.events_since(pool, case_id, 0):
            b = e["envelope"].get("body", {})
            if e["type"] == "consolidation.completed":
                rnd = rounds.get(b.get("run_id"))
                for o in b.get("outputs", []):
                    found[(o["kind"], _version(o["key"]))] = s.Document(kind=o["kind"], version=_version(o["key"]), status=None, round=rnd,
                                                                        formats=["json", *sorted((o.get("renditions") or {}))])
                for kind in ("review_pack", "provenance"):
                    if key := b.get(f"{kind}_key"):
                        found[(kind, _version(key))] = s.Document(kind=kind, version=_version(key), status=None, formats=["json"], round=rnd)
            elif e["type"] == "publish.completed":
                for p in b.get("published", []):
                    status[(p["kind"], str(p["version"]))] = p["status"]
        return [d.model_copy(update={"status": status.get(k)}) for k, d in found.items()]

    def read_object(key: str) -> bytes:
        if not system.objects.exists(key):
            raise HTTPException(404, "the file is not in the object store")
        return system.objects.get(key)

    def refused(e: Exception) -> HTTPException:
        code = next((c for t, c in REFUSED if isinstance(e, t)), 409)
        return HTTPException(code, f"{type(e).__name__}: {e}")

    # --- sign-in ----------------------------------------------------------------------------------------------
    @app.get("/api/people", response_model=list[s.Person])
    def people():
        return list(auth.people().values())

    @app.post("/api/session", response_model=s.Person)
    def sign_in(body: s.SignIn, response: Response):
        person = auth.people().get(body.person_id)
        if person is None:
            raise HTTPException(401, "not a demo user")
        auth.set_session(response, person.person_id)
        auth.audit(pool, person, "session.create", person.person_id)
        return person

    @app.get("/api/me", response_model=s.Person)
    def me(person: s.Person = Depends(anyone)):
        return person

    @app.delete("/api/session", response_model=s.Ok)
    def sign_out(response: Response, person: s.Person = Depends(anyone)):
        auth.clear_session(response)
        auth.audit(pool, person, "session.delete", person.person_id)
        return s.Ok()

    # --- cases, the flow diagram and the timeline --------------------------------------------------------------
    @app.get("/api/cases", response_model=list[s.CaseSummary])
    def cases(_: s.Person = Depends(anyone)):
        with pool.connection() as conn:
            rows = conn.cursor(row_factory=dict_row).execute("SELECT * FROM app.cases ORDER BY updated_at DESC").fetchall()
        return [summary(c) for c in rows]

    @app.get("/api/cases/{case_id}", response_model=s.CaseDetail)
    def case(case_id: str, _: s.Person = Depends(anyone)):
        c = case_or_404(case_id)
        p = pending(case_id)
        stopped = stopped_at(case_id)
        return s.CaseDetail(case=summary(c), classification=classification(case_id), runs=rec.runs_for_case(pool, case_id),
                            tasks=rec.tasks_for_case(pool, case_id), failures=rec.failures(pool, case_id),
                            review=s.PendingReview(**p) if p and p.get("review_id") else None,
                            hold=s.PendingHold(**p) if p and p.get("kind") == "hold" else None,
                            stopped_at=stopped, can_resume=stopped in system.runner.BEFORE)

    def stopped_at(case_id: str) -> str | None:
        """Where a failed case stopped: the step its checkpoint resumes from, or None while it is not failed."""
        st = system.runner.state(case_id) or {}
        return st.get("failed_in") if st.get("status") == "failed" else None

    @app.post("/api/cases/{case_id}/resume", response_model=s.Resumed)
    def resume(case_id: str, body: s.ResumeIn, person: s.Person = Depends(require_role("platform_admin"))):
        """Resume a failed case from its checkpoint: the step it stopped in runs again with fresh attempts, and each
        layer starts from its own checkpoint (orchestrator Runner.resume_failed). It runs in the background."""
        case_or_404(case_id)
        stopped = stopped_at(case_id)
        if stopped not in system.runner.BEFORE:
            raise HTTPException(409, f"{case_id} has not failed" if stopped is None else f"{case_id} stopped in {stopped}, "
                                                                                          "which can't be resumed")

        def go():
            try:
                system.runner.resume_failed(case_id, by=person.person_id)
            except Exception as e:  # the case's own records show where it stopped again
                log.warning("resume stopped: %s", type(e).__name__)
            finally:
                save_outputs(case_id)
        threading.Thread(target=go, daemon=True).start()
        auth.audit(pool, person, "resume", case_id if not body.note else f"{case_id}: {body.note[:200]}")
        return s.Resumed(case_id=case_id, resumed_from=stopped)

    @app.get("/api/cases/{case_id}/graph", response_model=s.Graph)
    def graph(case_id: str, _: s.Person = Depends(anyone)):
        case_or_404(case_id)
        return flow.graph(pool, case_id, pending(case_id))

    @app.get("/api/cases/{case_id}/steps", response_model=list[s.StepRecord])
    def steps(case_id: str, component: str | None = None, person: s.Person = Depends(anyone)):
        case_or_404(case_id)
        visible = auth.may_read_steps(person)
        content = ("input", "output", "checks", "reasoning")
        return [s.StepRecord(**{k: v for k, v in r.items() if k not in content or visible}, content_visible=visible)
                for r in rec.steps_for_case(pool, case_id, component)]

    def spans_of(trace_id: str) -> list[dict] | None:
        try:
            return jaeger.trace(trace_id)
        except httpx.HTTPError:
            return None

    @app.get("/api/cases/{case_id}/metrics", response_model=s.Metrics)
    def metrics(case_id: str, _: s.Person = Depends(anyone)):
        c = case_or_404(case_id)
        return case_metrics(pool, case_id, spans=spans_of(c["trace_id"]) or None)

    @app.get("/api/cases/{case_id}/events", response_class=StreamingResponse)
    async def events(case_id: str, request: Request, once: bool = False, last_event_id: str | None = Header(None),
                     _: s.Person = Depends(anyone)):
        case_or_404(case_id)
        return StreamingResponse(sse.stream(pool, case_id, last_event_id, once=once, ping=True), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # --- documents ----------------------------------------------------------------------------------------------
    @app.get("/api/cases/{case_id}/documents", response_model=list[s.Document])
    def document_list(case_id: str, _: s.Person = Depends(anyone)):
        case_or_404(case_id)
        return documents(case_id)

    @app.get("/api/cases/{case_id}/documents/{kind}/{version}/{fmt}", response_class=Response)
    def document(case_id: str, kind: str, version: str, fmt: str, person: s.Person = Depends(anyone)):
        case_or_404(case_id)
        if not any(d.kind == kind and d.version == version and fmt in d.formats for d in documents(case_id)):
            raise HTTPException(404, f"no {kind} version {version} as {fmt}")
        if not auth.may_read(person, classification(case_id)):
            raise HTTPException(403, "this case's classification does not allow your role to read its documents")
        key = ids.output_key(case_id, kind, version if version == "final" else int(version), fmt)
        return Response(read_object(key), media_type=MEDIA[fmt],
                        headers={"Content-Disposition": f'inline; filename="{kind}_{version}.{fmt}"'})

    @app.get("/api/cases/{case_id}/memory/{store}", response_model=s.MemoryView)
    def memory(case_id: str, store: str, person: s.Person = Depends(anyone)):
        """What a memory store holds for the case, as counts and IDs (the live flow's memory boxes write no step
        records). Topic labels only for the roles that may read step content."""
        from reqagent.config.loader import load_config, load_policies

        case_or_404(case_id)
        rows: list[tuple[str, str]] = []
        with pool.connection() as conn:
            q = lambda sql, *a: conn.execute(sql, a).fetchall()  # noqa: E731
            if store == "working":  # a run's scratch space: kept while it runs (its resume checkpoint), cleared when it finishes
                for run in rec.runs_for_case(pool, case_id):
                    rid = run["run_id"]
                    windows = q("SELECT jsonb_array_length(coalesce(plan->'windows', '[]'::jsonb)) FROM app.working_windows WHERE run_id = %s", rid)
                    stage = q("SELECT stage FROM app.working_progress WHERE run_id = %s", rid)
                    if windows or stage:
                        done = q("SELECT count(*), coalesce(sum(jsonb_array_length(items)), 0), coalesce(sum(dropped), 0) "
                                 "FROM app.working_items WHERE run_id = %s", rid)[0]
                        rows.append((rid, f"in use: {done[0]} of {windows[0][0] if windows else '?'} windows read · {done[1]} items kept, "
                                          f"{done[2]} dropped by the checks · stage {stage[0][0] if stage else '-'}"))
                        continue
                    read, items = q("SELECT count(*), coalesce(sum(CASE WHEN jsonb_typeof(output) = 'array' THEN jsonb_array_length(output) "
                                    "ELSE 0 END), 0) FROM app.step_io WHERE run_id = %s AND component = 'context.extract_items' "
                                    "AND status = 'ok'", rid)[0]
                    rows.append((rid, f"cleared when the run finished; it held {read} windows read, {items} items extracted"
                                 if read else "cleared when the run finished; no windows were read in this run"))
                rows = rows or [("Runs", "none yet")]
            elif store == "case":
                total, held = q("SELECT count(*), count(*) FILTER (WHERE quarantined) FROM app.case_parts WHERE case_id = %s", case_id)[0]
                rows.append(("Parts", f"{total} ({held} quarantined)"))
                rows.append(("Parts by file", ", ".join(f"{src}: {n}" for src, n in q(
                    "SELECT source, count(*) FROM app.case_parts WHERE case_id = %s GROUP BY 1 ORDER BY 1", case_id)) or "-"))
                rows.append(("Items", str(q("SELECT count(*) FROM app.case_items WHERE case_id = %s", case_id)[0][0])))
                topics = q("SELECT topic_id, topic->>'label' FROM app.case_topics WHERE case_id = %s ORDER BY topic_id", case_id)
                rows.append(("Topics", ", ".join(f"{t}" + (f" {label}" if auth.may_read_steps(person) and label else "")
                                                for t, label in topics) or "-"))
                rows.append(("Open questions", str(q("SELECT count(*) FROM app.case_open_questions WHERE case_id = %s", case_id)[0][0])))
                rows.append(("Tasks", ", ".join(f"{a} {st}: {n}" for a, st, n in q(
                    "SELECT agent, state, count(*) FROM app.tasks WHERE case_id = %s GROUP BY 1, 2 ORDER BY 1, 2", case_id)) or "-"))
            elif store == "configuration":
                config = system.config or load_config(ROOT / "config")
                rows.append(("Playbook", config.playbook.id))
                rows.append(("Need catalogue", config.needs.id))
                latest: dict[str, str] = {}
                for tid, t in config.templates.items():
                    step = t.get("step") or tid.split("@")[0]
                    if step not in latest or tuple(map(int, tid.rsplit("@", 1)[1].split("."))) > \
                            tuple(map(int, latest[step].rsplit("@", 1)[1].split("."))):
                        latest[step] = tid
                rows.append(("Prompt templates in force", ", ".join(sorted(latest.values()))))
                for d in config.needs.directory:  # the tool context: what the task builder gives each need's agent (C6)
                    rows.append((f"Need: {d.need}", f"{d.handled_by} · copies {', '.join(d.copied_inputs) or 'nothing'} · "
                                                    f"tools {', '.join(d.tools)}"))
                rows.append(("Glossary", ", ".join(f"{g.glossary} ({g.product_area}, {len(g.terms)} terms)" for g in config.glossaries)))
                rows.append(("Signal rules", ", ".join(r.id for r in config.signals.signal_rules)))
                lim = config.limits
                rows.append(("Limits", f"per case {lim.case.model_calls} model calls, {lim.case.tool_calls} tool calls, "
                                       f"{lim.case.review_rounds} review rounds · per round {lim.round.tasks} tasks · "
                                       f"per task {lim.task.attempts} attempts"))
                rows.append(("Models", f"primary {settings.llm_primary}, strong {settings.llm_strong}, fallback {settings.llm_fallback}"))
            elif store == "past_data":
                def kinds(sql, *a):
                    return ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in q(sql, *a)) or "none"
                rows.append(("Available from earlier cases", kinds(
                    "SELECT kind, count(*) FROM app.past_records WHERE case_id <> %s GROUP BY 1 ORDER BY 1", case_id)))
                rows.append(("Earlier cases", str(q("SELECT count(DISTINCT case_id) FROM app.past_records WHERE case_id <> %s", case_id)[0][0])))
                rows.append(("Added by this case on approval", kinds(
                    "SELECT kind, count(*) FROM app.past_records WHERE case_id = %s GROUP BY 1 ORDER BY 1", case_id)))
                searches, hits = q("SELECT count(*), coalesce(sum((output->'search_record'->>'results')::int), 0) FROM app.step_io "
                                   "WHERE case_id = %s AND component = 'retrieval.pack' "
                                   "AND output->'search_record'->>'tool' = 'past_data.search'", case_id)[0]
                rows.append(("Searched by this case", f"{searches} searches, {hits} results"))
            elif store == "policy_registry":
                registry = getattr(system, "policies", None) or load_policies(ROOT / "policies")
                rows.append(("Policies", ", ".join(f"{p.policy_id} v{p.version} ({p.kind})" for p in registry.all())))
            else:
                raise HTTPException(404, f"no memory store {store}")
        return s.MemoryView(store=store, rows=[s.MemoryRow(label=k, value=v) for k, v in rows])

    @app.get("/api/cases/{case_id}/learned", response_model=list[s.Learned])
    def learned(case_id: str, person: s.Person = Depends(anyone)):
        """What the approval added to the context (context.update): the approved requirements, decisions, open questions
        and terms, now in past data for later cases to find."""
        case_or_404(case_id)
        if not auth.may_read(person, classification(case_id)):
            raise HTTPException(403, "this case's classification does not allow your role to read its records")
        with pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(
                "SELECT record_id, kind, text, created_at FROM app.past_records WHERE case_id = %s ORDER BY kind, record_id",
                (case_id,)).fetchall()

    @app.get("/api/cases/{case_id}/messages", response_model=list[s.MessageSent])
    def messages(case_id: str, _: s.Person = Depends(anyone)):
        """What the channels sent about the case (Slack, email, inbox), links only."""
        case_or_404(case_id)
        with pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute(
                "SELECT channel, recipient, kind, ref_id, links, sent_at FROM app.channel_messages WHERE case_id = %s "
                "ORDER BY message_id", (case_id,)).fetchall()

    # --- every prompt sent to a model, as the model saw it (the model gateway keeps them per case) -------------------
    def prompt_records(case_id: str, person: s.Person) -> list[tuple[str, dict]]:
        case_or_404(case_id)
        if not auth.may_read(person, classification(case_id)):
            raise HTTPException(403, "this case's classification does not allow your role to read its prompts")
        prefix = f"case/{case_id}/prompts/"
        return [(k[len(prefix):], json.loads(system.objects.get(k))) for k in system.objects.list(prefix)]

    @app.get("/api/cases/{case_id}/prompts", response_model=list[s.PromptLogged])
    def prompts(case_id: str, person: s.Person = Depends(anyone)):
        return sorted((s.PromptLogged(name=n, **{k: r[k] for k in ("step", "model", "outcome", "at")})
                       for n, r in prompt_records(case_id, person)), key=lambda p: p.at)

    @app.get("/api/cases/{case_id}/prompts/{step}/{file}", response_model=s.PromptRecord)
    def prompt(case_id: str, step: str, file: str, person: s.Person = Depends(anyone)):
        found = dict(prompt_records(case_id, person)).get(f"{step}/{file}")
        if found is None:
            raise HTTPException(404, f"no prompt {step}/{file}")
        return s.PromptRecord(name=f"{step}/{file}", **found)

    # --- the case source viewer (GAP-022): where every citation links ------------------------------------------
    @app.get("/api/cases/{case_id}/parts/{part_id}", response_model=s.SourcePart)
    def source_part(case_id: str, part_id: str, person: s.Person = Depends(anyone)):
        case_or_404(case_id)
        if not auth.may_read(person, classification(case_id)):
            raise HTTPException(403, "this case's classification does not allow your role to read its sources")
        with pool.connection() as conn:
            row = conn.cursor(row_factory=dict_row).execute(
                "SELECT part, quarantined FROM app.case_parts WHERE case_id = %s AND part_id = %s", (case_id, part_id)).fetchone()
        if row is None:
            raise HTTPException(404, f"no part {part_id} in {case_id}")
        part = row["part"]
        return s.SourcePart(**{k: part.get(k) for k in ("part_id", "source", "kind", "text", "locator", "speaker")},
                            visibility=part.get("visibility", "visible"), flags=part.get("flags", []), quarantined=row["quarantined"])

    # --- review --------------------------------------------------------------------------------------------------
    @app.get("/api/cases/{case_id}/review", response_model=s.ReviewView)
    def review(case_id: str, person: s.Person = Depends(anyone)):
        case_or_404(case_id)
        events_ = rec.events_since(pool, case_id, 0)
        requests = [e["envelope"]["body"] for e in events_ if e["type"] == "review.request"]
        if not requests:
            raise HTTPException(404, "no review yet")
        req = requests[-1]
        decided = next(({"decision": e["envelope"]["body"].get("decision"), "decided_by": e["envelope"]["body"].get("decided_by"),
                         "role": e["envelope"]["body"].get("role"), "at": e["at"]}
                        for e in events_ if e["type"] == "review.decided" and e["envelope"]["body"].get("review_id") == req["review_id"]), None)
        p = pending(case_id)
        visible = auth.may_read(person, classification(case_id))
        key = req.get("review_pack_key")
        pack = json.loads(system.objects.get(key)) if visible and key and system.objects.exists(key) else None
        return s.ReviewView(review_id=req["review_id"], round=req["round"], open=bool(p and p.get("review_id") == req["review_id"]),
                            choices=(p or req).get("choices", []), rounds_left=req.get("rounds_left"),
                            open_question_ids=req.get("open_question_ids", []), policy_flags=req.get("policy_flags", []),
                            failed_tasks=req.get("failed_tasks", []), decided=decided, pack_visible=visible, pack=pack,
                            feedback_types=req.get("feedback_types", []))

    @app.post("/api/reviews/{review_id}/decision", response_model=s.DecisionOut)
    async def decide(review_id: str, body: s.DecisionIn, person: s.Person = Depends(require_role("requirement_owner"))):
        if system.review is None:
            raise HTTPException(503, "the review service is not available yet")
        try:
            await run_in_threadpool(system.review.decide, review_id, by=person.person_id, decision=body.decision,
                                    feedback=[f.model_dump() for f in body.feedback], confirm_plan=body.confirm_plan,
                                    close_reason=body.close_reason)
        except (PermissionError, LookupError, NotImplementedError, ValueError, RuntimeError) as e:
            log.info("decision on %s refused: %s", review_id, type(e).__name__)
            raise refused(e) from None
        auth.audit(pool, person, "review.decide", review_id)
        try:
            save_outputs(system.review.session(review_id).case_id)  # the next round, or the approved documents
        except Exception:  # noqa: BLE001 - nothing to save for an unknown review
            pass
        return s.DecisionOut(review_id=review_id, decision=body.decision)

    @app.post("/api/reviews/{review_id}/plan-preview", response_model=s.PlanPreview)
    async def plan_preview(review_id: str, body: s.PlanPreviewIn, _: s.Person = Depends(require_role("requirement_owner"))):
        """M15: the revision plan the feedback would trigger, shown before the reviewer confirms it. Changes nothing."""
        if system.review is None:
            raise HTTPException(503, "the review service is not available yet")
        try:
            plan = await run_in_threadpool(system.review.preview_plan, review_id, [f.model_dump() for f in body.feedback])
        except (PermissionError, LookupError, NotImplementedError, ValueError, RuntimeError) as e:
            log.info("plan preview of %s refused: %s", review_id, type(e).__name__)
            raise refused(e) from None
        return s.PlanPreview.model_validate(plan.model_dump(mode="json"))

    # --- the Guardrails hold (§4.10): the class owner decides each finding --------------------------------------
    def holds_service():
        holds = getattr(system, "holds", None)
        if holds is None:
            raise HTTPException(503, "the hold service is not available yet")
        return holds

    @app.get("/api/holds/{hold_id}", response_model=s.HoldView)
    def hold(hold_id: str, person: s.Person = Depends(anyone)):
        requests = holds_service().requests(hold_id)
        if not requests:
            raise HTTPException(404, f"no hold {hold_id}")
        if not ({r.owner_role for r in requests} | {"auditor"}) & set(person.roles):
            raise HTTPException(403, "only the owner of a class in this hold sees its findings")
        case_id = requests[0].request.case_id
        held = [e["envelope"]["body"] for e in rec.events_since(pool, case_id, 0)
                if e["type"] == "consolidation.held" and e["envelope"]["body"].get("hold_id") == hold_id]
        where = {f["finding_id"]: f for f in (held[-1]["findings"] if held else [])}  # IDs, classes and locations only
        findings, mine = [], []
        for r in requests:
            decided = {d.finding_id: d for d in (r.decision.decisions if r.decision else [])}
            for finding_id in r.request.finding_ids:
                f, d = where.get(finding_id, {}), decided.get(finding_id)
                findings.append(s.HoldFinding(finding_id=finding_id, class_=f.get("class", "unknown"), req_id=f.get("req_id"),
                                              location=f.get("location", {}), owner_role=r.owner_role, state=r.state,
                                              decision=d and d.decision, comment=d and d.comment, reason=d and d.reason,
                                              decided_by=r.decision.decided_by if r.decision else None))
                if r.state == "open" and r.owner_role in person.roles:
                    mine.append(finding_id)
        return s.HoldView(hold_id=hold_id, case_id=case_id, round=requests[0].request.round,
                          open=any(r.state == "open" for r in requests), findings=findings, mine=mine)

    @app.post("/api/holds/{hold_id}/decision", response_model=s.HoldDecisionOut)
    async def decide_hold(hold_id: str, body: s.HoldDecisionIn, person: s.Person = Depends(anyone)):
        holds = holds_service()
        try:
            decided = await run_in_threadpool(holds.decide_hold, hold_id, person.person_id, [d.model_dump() for d in body.decisions])
        except (PermissionError, LookupError, NotImplementedError, ValueError, RuntimeError) as e:
            log.info("hold decision on %s refused: %s", hold_id, type(e).__name__)
            raise refused(e) from None
        auth.audit(pool, person, "hold.decide", hold_id)
        save_outputs(getattr(decided, "case_id", None))
        return s.HoldDecisionOut(hold_id=hold_id, decided=[d.finding_id for d in decided.decisions])

    # --- traces ----------------------------------------------------------------------------------------------------
    @app.get("/api/cases/{case_id}/trace", response_model=s.Trace)
    def trace(case_id: str, _: s.Person = Depends(anyone)):
        c = case_or_404(case_id)
        spans = spans_of(c["trace_id"])
        link = f"{settings.jaeger_url.rstrip('/')}/trace/{ids.otel_trace_id(c['trace_id']):032x}"
        return s.Trace(trace_id=c["trace_id"], jaeger_url=link, available=spans is not None, spans=[
            s.Span(span_id=x["span_id"], parent_id=x["parent_id"], name=x["name"], start_ns=x["start_ns"],
                   duration_ms=(x["end_ns"] - x["start_ns"]) / 1e6,
                   attributes={k: v for k, v in x["attributes"].items() if isinstance(v, str | int | float | bool)})
            for x in sorted(spans or [], key=lambda x: x["start_ns"])])

    # --- the knowledge base ---------------------------------------------------------------------------------------
    @app.get("/api/knowledge", response_model=list[s.KnowledgeCollection])
    def knowledge(_: s.Person = Depends(anyone)):
        from reqagent.knowledge.collections import load_collections
        from reqagent.knowledge.store import KnowledgeStore

        indexed = {r.collection: r.documents for r in KnowledgeStore(pool).report()}
        with pool.connection() as conn:  # each file's Guardrails screen when it was indexed: parts kept and quarantined
            screened = {r[0]: r[1] for r in conn.execute(
                "SELECT DISTINCT ON (input->>'doc_id') input->>'doc_id', output FROM app.step_io "
                "WHERE component = 'knowledge.guardrails' AND status = 'ok' ORDER BY input->>'doc_id', step_io_id DESC")}
        return [s.KnowledgeCollection(**c.model_dump(include={"name", "description", "owner_role", "classification"}),
                                      documents=[d.model_dump() | {"guardrails": screened.get(d.doc_id)} for d in indexed.get(c.name, [])])
                for c in load_collections().values()]

    @app.get("/api/evals/models", response_model=list[s.ModelEval])
    def model_evals(_: s.Person = Depends(anyone)):
        """Model evals from real runs: per model step and model, how its calls ended, with average tokens and time."""
        from reqagent.stores.model_calls import ModelCalls

        return ModelCalls(pool).summary()

    @app.get("/api/evals", response_model=list[s.EvalResult])
    def evals(_: s.Person = Depends(anyone)):
        """The latest eval result per agent and per knowledge collection (make seed runs them)."""
        with pool.connection() as conn:
            rows = conn.cursor(row_factory=dict_row).execute(
                "SELECT DISTINCT ON (kind, subject) kind, subject, result, scores, run_at FROM app.eval_results "
                "ORDER BY kind, subject, eval_id DESC").fetchall()
        return rows

    # --- a new package ------------------------------------------------------------------------------------------
    def save_outputs(case_id: str | None) -> None:
        """Like `make run`: the case's outputs saved locally under outputs/<case_id>/ (REQAGENT_OUTPUTS_DIR), and its
        answer-key score when it has one. Called whenever a case pauses or finishes; in the background."""
        if not case_id:
            return

        def write():
            from reqagent import outputs, stack

            try:
                outputs.write_outputs(system, case_id, settings.outputs_dir, inputs={"source": "ui"})
                stack.record_output_eval(pool, case_id, settings.outputs_dir)
            except Exception as e:  # noqa: BLE001 - the case's own records are complete; only the local copy is missing
                log.warning("outputs for %s not saved: %s", case_id, type(e).__name__)
        threading.Thread(target=write, daemon=True).start()

    def run_case(envelope) -> None:
        body = envelope.get("body", envelope) if isinstance(envelope, dict) else getattr(envelope, "body", {}) or {}
        try:
            system.runner.submit(envelope)
        except Exception as e:  # the case's own records show where it stopped
            log.warning("case run stopped: %s", type(e).__name__)
        finally:
            save_outputs(body.get("case_id"))

    accounts = {a["account_id"]: a for a in yaml.safe_load((ROOT / "config" / "accounts.yaml").read_text())}

    @app.get("/api/accounts", response_model=list[s.Account])
    def list_accounts(person: s.Person = Depends(require_role("submitter"))):
        """The customer accounts a package can be submitted for (a stand-in for the CRM)."""
        return list(accounts.values())

    @app.post("/api/packages", response_model=s.PackageOut)
    async def submit(form: str = Form(...), files: list[UploadFile] = File(...),
                     person: s.Person = Depends(require_role("submitter"))):
        from reqagent.ingestion import sources

        data = {f.filename: await f.read() for f in files}
        try:
            submission, data = sources.upload(json.loads(form), data, submitted_by=person.person_id, accounts=accounts)
        except (ValueError, PermissionError) as e:
            raise refused(e) from None
        layer = copy.copy(system.ingestion)  # the case then runs in the background, so the upload returns once stored
        layer.emit = lambda envelope: threading.Thread(target=run_case, args=(envelope,), daemon=True).start()
        from reqagent.ingestion.gateway import PackageRefused
        try:
            result = await run_in_threadpool(layer.ingest, submission, data)
        except PackageRefused as e:  # refused whole before any file is read: a bad header, or who may submit
            log.info("package refused: %s", type(e).__name__)
            # ponytail: told apart by the message; give PackageRefused a reason field if more kinds appear
            raise HTTPException(400 if str(e).startswith("invalid header") else 403, str(e)) from None
        auth.audit(pool, person, "package.submit", result.package_id)
        return s.PackageOut(case_id=result.case_id, package_id=result.package_id, status=result.status,
                            rejections=[s.Rejection(file_name=r.file_name, reason=r.reason) for r in result.rejections])

    return app


if __name__ == "__main__":  # python -m reqagent.api.app --openapi <file>: the schema the UI's types are generated from
    import sys
    from types import SimpleNamespace

    class _NoPool:
        def connection(self):
            from contextlib import nullcontext
            return nullcontext(SimpleNamespace(execute=lambda *a: None))

    spec = create_app(SimpleNamespace(pool=_NoPool(), runner=None, ingestion=None, review=None, holds=None, objects=None,
                                      config=None)).openapi()
    open(sys.argv[sys.argv.index("--openapi") + 1], "w").write(json.dumps(spec, indent=1) + "\n")
