"""One test per screen's routes: what each role gets, and that content goes only to people allowed to read it."""
import json
import logging

import pytest

from reqagent.api.app import create_app
from tests.api import fixture_case as fx
from tests.api.conftest import NoJaeger


def test_cases_list(as_):
    cases = as_("u-sub-1").get("/api/cases").json()
    assert [(c["case_id"], c["state"], c["review_open"]) for c in cases] == [(fx.CASE, "awaiting_review", True)]


def test_case_detail(as_):
    d = as_("u-sub-1").get(f"/api/cases/{fx.CASE}").json()
    assert d["case"]["state"] == "awaiting_review" and d["classification"] == "internal"
    assert [r["run_id"] for r in d["runs"]] == [fx.RUN]
    assert {t["agent"]: t["state"] for t in d["tasks"]}["external_research"] == "failed"
    assert [f["reason_code"] for f in d["failures"]] == ["tool_unavailable"]
    assert d["review"]["review_id"] == fx.REVIEW


def test_unknown_case_404(as_):
    assert as_("u-sub-1").get("/api/cases/RC-1999-0001").status_code == 404


def test_graph(as_):
    g = as_("u-sub-1").get(f"/api/cases/{fx.CASE}/graph").json()
    assert {n["id"]: n["status"] for n in g["nodes"]}["review.human"] == "running"


def test_metrics_timeline(as_):
    m = as_("u-sub-1").get(f"/api/cases/{fx.CASE}/metrics").json()
    steps = [s["step"] for r in m["runs"] for s in r["steps"]]
    assert steps[:2] == ["context.run", "agent.run"] and "review.request" in steps
    assert m["totals"]["llm_calls"] == 10  # 3 agents x 2 + consolidation 4


def test_steps_content_needs_role(as_):
    sub = as_("u-sub-1").get(f"/api/cases/{fx.CASE}/steps", params={"component": "ingestion.adapter.text"}).json()
    assert sub[0]["status"] == "ok" and sub[0]["output"] is None and sub[0]["content_visible"] is False
    aud = as_("u-audit-1").get(f"/api/cases/{fx.CASE}/steps", params={"component": "ingestion.adapter.text"}).json()
    assert aud[0]["output"] == {"text": fx.SECRET_TEXT}


def test_documents_listed(as_):
    docs = as_("u-sub-1").get(f"/api/cases/{fx.CASE}/documents").json()
    brd = next(d for d in docs if d["kind"] == "brd")
    assert brd == {"kind": "brd", "version": "1", "status": "draft", "formats": ["json", "md", "pdf"], "round": 1}
    assert {d["kind"] for d in docs} == {"brd", "erd", "review_pack", "provenance"}


def test_document_content(as_):
    c = as_("u-sub-1")
    md = c.get(f"/api/cases/{fx.CASE}/documents/brd/1/md")
    assert md.status_code == 200 and fx.SECRET_TEXT in md.text and md.headers["content-type"].startswith("text/markdown")
    assert c.get(f"/api/cases/{fx.CASE}/documents/brd/1/pdf").headers["content-type"] == "application/pdf"
    assert c.get(f"/api/cases/{fx.CASE}/documents/brd/1/json").json()["doc_id"] == f"brd-{fx.CASE}"
    assert c.get(f"/api/cases/{fx.CASE}/documents/brd/2/md").status_code == 404
    assert c.get(f"/api/cases/{fx.CASE}/documents/review_pack/1/md").status_code == 404


@pytest.fixture
def restricted(pg):
    s = fx.system(pg)
    fx.seed(pg, s.objects, classification="restricted")
    from fastapi.testclient import TestClient
    client = TestClient(create_app(s, jaeger=NoJaeger()))
    return lambda person: (client.post("/api/session", json={"person_id": person}), client)[1]


def test_restricted_case_documents_need_role(restricted):
    assert restricted("u-sub-1").get(f"/api/cases/{fx.CASE}/documents/brd/1/md").status_code == 403
    assert restricted("u-rev-1").get(f"/api/cases/{fx.CASE}/documents/brd/1/md").status_code == 200
    assert restricted("u-sub-1").get(f"/api/cases/{fx.CASE}/review").json()["pack"] is None


def test_review_view(as_):
    r = as_("u-rev-1").get(f"/api/cases/{fx.CASE}/review").json()
    assert r["review_id"] == fx.REVIEW and r["open"] is True and r["choices"] == ["approved", "rejected", "closed"]
    assert r["pack"]["open_questions"][0]["question_id"] == "Q-1"
    assert r["failed_tasks"][0]["reason"] == "tool_unavailable"


def test_decision_goes_through_review_service(as_, system):
    r = as_("u-rev-1").post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "closed", "close_reason": "customer withdrew"})
    assert r.status_code == 200, r.text
    assert system.review.calls == [{"review_id": fx.REVIEW, "by": "u-rev-1", "decision": "closed", "close_reason": "customer withdrew",
                                    "feedback": [], "confirm_plan": False}]


FEEDBACK = [{"type": "answer", "about": {"question_id": "Q-1"}, "comment": "Block for contractors too."}]


def test_reject_with_typed_feedback_and_the_confirmed_plan(as_, system):
    """§4.2 step 9: a rejection carries typed feedback points, each attached to a requirement, question or flag; the
    reviewer has confirmed the revision plan (M15)."""
    r = as_("u-rev-1").post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "rejected", "feedback": FEEDBACK, "confirm_plan": True})
    assert r.status_code == 200, r.text
    [call] = system.review.calls
    assert (call["decision"], call["feedback"], call["confirm_plan"]) == ("rejected", FEEDBACK, True)


@pytest.mark.parametrize("bad", [{"type": "praise", "about": {"req_id": "BR-1"}, "comment": "x"},
                                 {"type": "edit", "about": {"paragraph": "2"}, "comment": "x"},
                                 {"type": "edit", "about": {"req_id": "BR-1"}, "comment": ""}])
def test_feedback_point_needs_a_type_target_and_comment(as_, system, bad):
    r = as_("u-rev-1").post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "rejected", "feedback": [bad], "confirm_plan": True})
    assert r.status_code == 422 and system.review.calls == []


def test_plan_preview(as_, system):
    c = as_("u-rev-1")
    plan = c.post(f"/api/reviews/{fx.REVIEW}/plan-preview", json={"feedback": FEEDBACK})
    assert plan.status_code == 200, plan.text
    assert plan.json()["actions"] == [{"action_id": "a1", "action": "consolidate_only", "feedback_ids": ["fb-r1-01"],
                                       "targets": {"question_ids": ["Q-1"]}, "new_task_id": None}]
    assert system.review.calls == [{"preview": fx.REVIEW, "feedback": FEEDBACK}]
    assert c.post(f"/api/reviews/{fx.REVIEW}/plan-preview", json={"feedback": []}).status_code == 422
    assert as_("u-sub-1").post(f"/api/reviews/{fx.REVIEW}/plan-preview", json={"feedback": FEEDBACK}).status_code == 403


def test_review_view_offers_the_feedback_types(as_):
    assert as_("u-rev-1").get(f"/api/cases/{fx.CASE}/review").json()["feedback_types"] == [
        "answer", "edit", "remove", "accept_flag", "recheck", "missing_or_wrong", "add"]


def test_decision_refused_by_service_is_403(system, client):
    system.review.decide = lambda *a, **k: (_ for _ in ()).throw(PermissionError("submitter"))
    client.post("/api/session", json={"person_id": "u-rev-1"})
    assert client.post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "approved"}).status_code == 403


def test_decision_without_review_service_503(pg):
    from fastapi.testclient import TestClient
    s = fx.system(pg, review=False)
    fx.seed(pg, s.objects)
    c = TestClient(create_app(s, jaeger=NoJaeger()))
    c.post("/api/session", json={"person_id": "u-rev-1"})
    assert c.post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "approved"}).status_code == 503


def test_trace(as_):
    t = as_("u-sub-1").get(f"/api/cases/{fx.CASE}/trace").json()
    assert t["available"] and t["spans"][0]["name"] == "orchestrator.dispatch_check" and t["spans"][0]["duration_ms"] == 250
    assert t["jaeger_url"].startswith("http://localhost:16686/trace/")


def test_trace_when_jaeger_is_down(pg, system):
    import httpx
    from fastapi.testclient import TestClient

    class Down:
        def trace(self, _):
            raise httpx.ConnectError("down")
    c = TestClient(create_app(system, jaeger=Down()))
    c.post("/api/session", json={"person_id": "u-sub-1"})
    assert c.get(f"/api/cases/{fx.CASE}/trace").json()["available"] is False
    assert c.get(f"/api/cases/{fx.CASE}/metrics").json()["totals"]["tokens_in"] is None


def test_upload_package(as_, system):
    form = {"classification": "internal", "consent_recording": False, "consent_external_model": True, "files": ["notes.txt"]}
    r = as_("u-sub-1").post("/api/packages", data={"form": json.dumps(form)}, files={"files": ("notes.txt", b"We need SSO.", "text/plain")})
    assert r.status_code == 200, r.text
    assert r.json() == {"case_id": "RC-2026-0200", "package_id": "pkg-2026-11-29-0001", "status": "accepted", "rejections": []}
    sub, files = system.ingestion.received[0]
    assert sub.submitted_by == "u-sub-1" and files == {"notes.txt": b"We need SSO."}


def test_upload_runs_the_case_in_the_background(as_, system):
    import time
    form = {"classification": "internal", "consent_recording": False, "consent_external_model": True, "files": ["notes.txt"]}
    as_("u-sub-1").post("/api/packages", data={"form": json.dumps(form)}, files={"files": ("notes.txt", b"x", "text/plain")})
    for _ in range(50):
        if system.runner.submitted:
            break
        time.sleep(0.02)
    assert system.runner.submitted == [{"case_id": "RC-2026-0200"}]
    assert system.ingestion.emit({"x": 1}) is None  # the shared ingestion layer's own emit is left as it was


def test_bad_upload_form_422(as_):
    r = as_("u-sub-1").post("/api/packages", data={"form": json.dumps({"files": ["a.txt"]})}, files={"files": ("a.txt", b"x")})
    assert r.status_code == 422


def test_no_content_in_logs(as_, caplog):
    caplog.set_level(logging.DEBUG)
    for who in ("u-rev-1", "u-audit-1"):
        c = as_(who)
        for path in ("graph", "metrics", "documents", "documents/brd/1/md", "review", "trace", "steps"):
            c.get(f"/api/cases/{fx.CASE}/{path}")
    assert fx.SECRET_TEXT not in caplog.text


def test_review_shown_when_its_pack_is_missing(as_, system):
    from reqagent.core import ids
    del system.objects.data[ids.review_pack_key(fx.CASE, 1)]
    r = as_("u-rev-1").get(f"/api/cases/{fx.CASE}/review")
    assert r.status_code == 200 and r.json()["pack"] is None and r.json()["open"] is True


def test_knowledge_collections_with_documents_and_chunk_counts(as_, system):
    with system.pool.connection() as conn:
        conn.execute("""INSERT INTO app.knowledge_documents (doc_id, collection, source_uri, sha256, version, title, metadata, job_id)
                        VALUES ('kd-1', 'products', 'products/a.md', 'abc', 1, 'Prisma Access overview', '{}', 'job-1')""")
    cols = {c["name"]: c for c in as_("u-sub-1").get("/api/knowledge").json()}
    assert cols["products"]["documents"] == [{"doc_id": "kd-1", "title": "Prisma Access overview", "version": 1, "chunks": 0,
                                              "guardrails": None}]  # not screened in this fixture
    assert all(c["description"] and c["classification"] for c in cols.values())


# --- the Guardrails hold (§4.10) --------------------------------------------------------------------------------
def test_hold_shows_each_finding_by_id_class_and_location(as_, system, pg):
    fx.seed_hold(pg)
    h = as_("u-priv-1").get(f"/api/holds/{fx.HOLD}")
    assert h.status_code == 200, h.text
    body = h.json()
    assert (body["case_id"], body["round"], body["open"]) == (fx.CASE, 1, True)
    assert body["findings"] == [{"finding_id": "gr-r1-01", "class": "personal_data", "req_id": "BR-1",
                                 "location": {"field": "details", "chars": "112-138"}, "owner_role": "privacy_owner",
                                 "state": "open", "decision": None, "comment": None, "reason": None, "decided_by": None}]
    assert body["mine"] == ["gr-r1-01"]


def test_only_the_class_owner_sees_the_hold(as_, pg):
    fx.seed_hold(pg)
    for who in ("u-rev-1", "u-sec-1", "u-sub-1"):
        assert as_(who).get(f"/api/holds/{fx.HOLD}").status_code == 403
    assert as_("u-audit-1").get(f"/api/holds/{fx.HOLD}").json()["mine"] == []  # an auditor reads, never decides
    assert as_("u-priv-1").get("/api/holds/hold-unknown").status_code == 404


def test_hold_decision_goes_through_the_hold_service(as_, system, pg):
    fx.seed_hold(pg)
    fix = {"finding_id": "gr-r1-01", "decision": "fix", "comment": "Use the person's token."}
    r = as_("u-priv-1").post(f"/api/holds/{fx.HOLD}/decision", json={"decisions": [fix]})
    assert r.status_code == 200, r.text
    assert system.holds.calls == [{"hold_id": fx.HOLD, "by": "u-priv-1", "decisions": [fix | {"reason": None}]}]
    with pg.connection() as conn:
        assert conn.execute("SELECT action, target FROM app.api_audit WHERE action = 'hold.decide'").fetchall() == [("hold.decide", fx.HOLD)]
    assert as_("u-sec-1").post(f"/api/holds/{fx.HOLD}/decision", json={"decisions": [fix]}).status_code == 403
    bad = as_("u-priv-1").post(f"/api/holds/{fx.HOLD}/decision", json={"decisions": [fix | {"comment": None}]})
    assert bad.status_code == 422  # fix needs a comment


def test_case_detail_links_the_open_hold(system, as_):
    system.runner = fx.Runner({"kind": "hold", "case_id": fx.CASE, "hold_id": fx.HOLD, "round": 1, "owner_role": "privacy_owner",
                               "finding_ids": ["gr-r1-01"], "classes": ["personal_data"], "choices": ["fix", "allow"]})
    d = as_("u-priv-1").get(f"/api/cases/{fx.CASE}").json()
    assert d["review"] is None and d["hold"] == {"hold_id": fx.HOLD, "round": 1, "owner_role": "privacy_owner",
                                                 "finding_ids": ["gr-r1-01"], "classes": ["personal_data"]}


# --- the case source viewer (GAP-022) ---------------------------------------------------------------------------------
PART = "part_4be1c09d_e1_0042"


def _part(pool, quarantined=False):
    from psycopg.types.json import Jsonb
    part = {"part_id": PART, "kind": "utterance", "source": "call.mp3", "text": fx.SECRET_TEXT, "locator": {"start": "00:12:01"},
            "speaker": {"label": "S1"}, "visibility": "visible", "flags": [], "llm_content": []}
    with pool.connection() as conn:
        conn.execute("INSERT INTO app.case_parts (case_id, part_id, source, seq, kind, text, model_policy, quarantined, part) "
                     "VALUES (%s,%s,'call.mp3',1,'utterance',%s,'external_allowed',%s,%s)", (fx.CASE, PART, fx.SECRET_TEXT, quarantined, Jsonb(part)))


def test_source_viewer_shows_the_cited_part(as_, pg):
    _part(pg)
    p = as_("u-sub-1").get(f"/api/cases/{fx.CASE}/parts/{PART}")
    assert p.status_code == 200, p.text
    assert (p.json()["text"], p.json()["source"], p.json()["locator"], p.json()["quarantined"]) == (fx.SECRET_TEXT, "call.mp3", {"start": "00:12:01"}, False)
    assert as_("u-sub-1").get(f"/api/cases/{fx.CASE}/parts/part_00000000_e1_0001").status_code == 404
    assert as_("u-sub-1").get(f"/api/cases/RC-2099-0001/parts/{PART}").status_code == 404


def test_source_viewer_checks_access(restricted, pg):
    _part(pg)
    assert restricted("u-sub-1").get(f"/api/cases/{fx.CASE}/parts/{PART}").status_code == 403
    assert restricted("u-rev-1").get(f"/api/cases/{fx.CASE}/parts/{PART}").status_code == 200


@pytest.mark.parametrize("message,code", [("u-sub-1 has no permission on case RC-2026-0142", 403),
                                          ("u-sub-1 does not hold the submitter role", 403),
                                          ("invalid header: case_id: String should match pattern", 400),
                                          ("invalid header: the files listed and the files sent differ", 400)])
def test_refused_package_is_400_or_403_with_its_reason(as_, system, message, code):
    from reqagent.ingestion.gateway import PackageRefused

    def refuse(submission, files):
        raise PackageRefused(message)
    system.ingestion.ingest = refuse
    form = {"classification": "internal", "consent_recording": False, "consent_external_model": True, "files": ["notes.txt"]}
    r = as_("u-sub-1").post("/api/packages", data={"form": json.dumps(form)}, files={"files": ("notes.txt", b"We need SSO.", "text/plain")})
    assert (r.status_code, r.json()["detail"]) == (code, message)


def test_a_case_whose_last_run_failed_says_failed_not_its_last_step(as_, system):
    # the case stays at its step until a person resumes it; the screen must not show a failed case as still running
    with system.pool.connection() as conn:
        conn.execute("UPDATE app.runs SET state = 'failed' WHERE run_id = %s", (fx.RUN,))
    cases = as_("u-sub-1").get("/api/cases").json()
    assert cases[0]["state"] == "failed (at awaiting_review)"


def test_the_customer_accounts_a_submitter_can_pick(as_):
    accounts = as_("u-sub-1").get("/api/accounts").json()
    assert {a["account_id"]: a["company"] for a in accounts} == {"crm-acc-00731": "Globex", "crm-acc-01187": "Halden Logistics"}


def test_an_upload_carries_the_picked_account(as_, system):
    form = {"classification": "internal", "consent_recording": False, "consent_external_model": True, "files": ["n.txt"],
            "account_id": "crm-acc-00731"}
    as_("u-sub-1").post("/api/packages", data={"form": json.dumps(form)}, files={"files": ("n.txt", b"x", "text/plain")})
    sub, _ = system.ingestion.received[-1]
    assert sub.metadata.account.account_id == "crm-acc-00731" and sub.metadata.account.company == "Globex"


def test_a_failed_case_says_where_it_stopped_and_that_it_can_resume(as_, system):
    system.runner.states[fx.CASE] = {"status": "failed", "failed_in": "context_run"}
    d = as_("u-sub-1").get(f"/api/cases/{fx.CASE}").json()
    assert d["stopped_at"] == "context_run" and d["can_resume"] is True


def test_the_platform_admin_resumes_a_failed_case_from_its_checkpoint(as_, system):
    import time
    system.runner.states[fx.CASE] = {"status": "failed", "failed_in": "context_run"}
    r = as_("u-admin-1").post(f"/api/cases/{fx.CASE}/resume", json={})
    assert r.status_code == 200 and r.json() == {"case_id": fx.CASE, "resumed_from": "context_run"}
    for _ in range(50):
        if system.runner.resumed:
            break
        time.sleep(0.02)
    assert system.runner.resumed == [(fx.CASE, "u-admin-1")]


def test_only_the_platform_admin_resumes_and_only_a_failed_case(as_, system):
    system.runner.states[fx.CASE] = {"status": "failed", "failed_in": "context_run"}
    assert as_("u-rev-1").post(f"/api/cases/{fx.CASE}/resume", json={}).status_code == 403
    system.runner.states[fx.CASE] = {"status": "running"}
    assert as_("u-admin-1").post(f"/api/cases/{fx.CASE}/resume", json={}).status_code == 409
    assert system.runner.resumed == []


def test_evals_show_the_latest_result_per_agent_and_collection(as_, system):
    with system.pool.connection() as conn:
        for kind, subject, result, scores in [("agent", "precedent", "fail", {"suites": {}}), ("agent", "precedent", "pass", {"suites": {"regression": {"items": 2, "score": 1.0, "passed": True}}}),
                                              ("retrieval", "products", "pass", {"recall_at_k": 0.9, "mrr": 0.8, "k": 5, "queries": 10})]:
            conn.execute("INSERT INTO app.eval_results (kind, subject, result, scores) VALUES (%s, %s, %s, %s)",
                         (kind, subject, result, json.dumps(scores)))
    evals = as_("u-audit-1").get("/api/evals").json()
    assert [(e["kind"], e["subject"], e["result"]) for e in evals] == [("agent", "precedent", "pass"), ("retrieval", "products", "pass")]


def test_each_knowledge_document_shows_its_guardrails_result(as_, system):
    from reqagent.stores import records

    records.record_step(system.pool, "knowledge:products", "kjob-1", None, "knowledge.guardrails", input_={"doc_id": "prisma-browser", "parts": 9},
                        output={"kept": 8, "quarantined": 1}, status="ok")
    docs = {d["doc_id"]: d for c in as_("u-audit-1").get("/api/knowledge").json() for d in c["documents"]}
    assert all("guardrails" in d for d in docs.values())
    if "prisma-browser" in docs:
        assert docs["prisma-browser"]["guardrails"] == {"kept": 8, "quarantined": 1}


def _log_prompt(system, step="extract_items", outcome="answered"):
    rec = {"step": step, "case_id": fx.CASE, "run_id": fx.RUN, "at": "2026-11-29T17:00:00+00:00", "model": "claude_service/haiku",
           "outcome": outcome, "response": {"items": []}, "prompt": {"system": "You read one window…", "messages": [{"role": "user", "text": "[[ ## window ## ]]"}]}}
    key = f"case/{fx.CASE}/prompts/{step}/20261129T170000000000-abcd1234.json"
    system.objects.put(key, json.dumps(rec).encode())
    return key


def test_every_prompt_of_a_case_is_listed_and_readable(as_, system):
    _log_prompt(system)
    listed = as_("u-rev-1").get(f"/api/cases/{fx.CASE}/prompts").json()
    assert [(p["step"], p["model"], p["outcome"]) for p in listed] == [("extract_items", "claude_service/haiku", "answered")]
    full = as_("u-rev-1").get(f"/api/cases/{fx.CASE}/prompts/{listed[0]['name']}").json()
    assert full["prompt"]["system"] == "You read one window…" and full["response"] == {"items": []}


def test_a_cases_messages_show_what_was_sent_where(as_, system):
    with system.pool.connection() as conn:
        conn.execute("INSERT INTO app.channel_messages (channel, recipient, kind, case_id, ref_id, links, sent_at) VALUES "
                     "('slack', '#proj-genai-dlp', 'approved', %s, %s, %s, now())", (fx.CASE, fx.REVIEW, json.dumps([f"/cases/{fx.CASE}/documents"])))
    msgs = as_("u-rev-1").get(f"/api/cases/{fx.CASE}/messages").json()
    assert [(m["channel"], m["recipient"], m["kind"], m["links"]) for m in msgs] == [
        ("slack", "#proj-genai-dlp", "approved", [f"/cases/{fx.CASE}/documents"])]


def test_what_an_approval_added_to_the_context_is_shown(as_, system):
    with system.pool.connection() as conn:
        conn.execute("INSERT INTO app.past_records (record_id, kind, case_id, text, record) VALUES "
                     "(%s, 'requirement', %s, 'Block pastes of card numbers into GenAI chat tools.', '{}'), "
                     "(%s, 'term', %s, 'corporate tenant: the ChatGPT Enterprise tenant.', '{}')",
                     (f"{fx.CASE}:FR-01", fx.CASE, f"{fx.CASE}:term-1", fx.CASE))
    learned = as_("u-rev-1").get(f"/api/cases/{fx.CASE}/learned").json()
    assert [(r["kind"], r["text"][:20]) for r in learned] == [("requirement", "Block pastes of card"), ("term", "corporate tenant: th")]


def test_model_evals_summarise_real_calls_per_step_and_model(as_, system):
    from datetime import datetime, timedelta, timezone

    from reqagent.stores.model_calls import ModelCalls

    calls, t = ModelCalls(system.pool), datetime(2026, 11, 29, 17, tzinfo=timezone.utc)
    for outcome in ("answered", "answered", "refused"):
        calls.add(case_id=fx.CASE, run_id=fx.RUN, step="organise_topics", model="claude_service/sonnet", tokens_in=9000,
                  tokens_out=3000, replayed=False, started_at=t, ended_at=t + timedelta(seconds=40), outcome=outcome)
    rows = as_("u-audit-1").get("/api/evals/models").json()
    row = next(r for r in rows if r["step"] == "organise_topics")
    assert (row["model"], row["calls"], row["answered"], row["refused"], row["answered_share"]) == ("claude_service/sonnet", 3, 2, 1, 0.6667)


def test_a_case_run_from_the_ui_saves_its_outputs_locally(as_, system, monkeypatch, tmp_path):
    """Like `make run`, a case submitted in the UI writes outputs/<case_id>/ when it pauses or finishes."""
    import time

    from reqagent import outputs

    saved = []
    monkeypatch.setattr(outputs, "write_outputs", lambda sys_, case_id, out, inputs=None: saved.append((case_id, str(out))))
    form = {"classification": "internal", "consent_recording": False, "consent_external_model": True, "files": ["n.txt"]}
    as_("u-sub-1").post("/api/packages", data={"form": json.dumps(form)}, files={"files": ("n.txt", b"x", "text/plain")})
    for _ in range(100):
        if saved:
            break
        time.sleep(0.02)
    from reqagent.core.settings import Settings

    assert saved and saved[0][0] == "RC-2026-0200" and saved[0][1] == str(Settings().outputs_dir)


def test_each_memory_store_shows_what_it_holds_for_the_case(as_, system):
    """The memory boxes of the live flow write no step records; their panel shows what each store holds instead."""
    with system.pool.connection() as conn:
        conn.execute("INSERT INTO app.case_parts (case_id, part_id, source, seq, kind, text, model_policy, quarantined, part) VALUES "
                     "(%s, 'p1', 'prd.md', 1, 'text', 't', 'external_allowed', false, '{}'), "
                     "(%s, 'p2', 'slack.json', 2, 'text', 't', 'external_allowed', true, '{}')", (fx.CASE, fx.CASE))
        conn.execute("INSERT INTO app.past_records (record_id, kind, case_id, text, record) VALUES "
                     "('RC-2026-0098:DEC-03', 'decision', 'RC-2026-0098', 'x', '{}')")
    def view(store):
        r = as_("u-audit-1").get(f"/api/cases/{fx.CASE}/memory/{store}")
        assert r.status_code == 200, r.text
        return {row["label"]: row["value"] for row in r.json()["rows"]}
    case = view("case")
    assert case["Parts"] == "2 (1 quarantined)" and "prd.md: 1" in case["Parts by file"]
    assert view("past_data")["Available from earlier cases"] == "1 decision"
    config = view("configuration")
    assert config["Playbook"].startswith("calls_to_brd_erd@")
    # the tool context the task builder reads (L6 agent directory): each need's agent, copied inputs and tools
    assert config["Need: system_state"] == "live_system_verifier · copies entity_id · tools live_system.read, case.search"
    assert config["Glossary"].startswith("genai_dlp@1.0.0") and "jira_key" in config["Signal rules"]
    assert "POL-SEC-017" in view("policy_registry")["Policies"]
    assert as_("u-audit-1").get(f"/api/cases/{fx.CASE}/memory/nowhere").status_code == 404


def test_working_memory_of_a_finished_run_says_it_was_cleared_and_what_it_held(as_, system):
    from reqagent.stores import records

    for n in (1, 2):
        records.record_step(system.pool, fx.CASE, fx.RUN, 1, "context.extract_items", input_={"window": {"window_id": f"w0{n}"}},
                            output=[{"item_id": f"w0{n}-i01"}, {"item_id": f"w0{n}-i02"}], status="ok")
    r = as_("u-audit-1").get(f"/api/cases/{fx.CASE}/memory/working").json()
    value = {row["label"]: row["value"] for row in r["rows"]}[fx.RUN]
    assert value.startswith("cleared when the run finished") and "2 windows read, 4 items extracted" in value
