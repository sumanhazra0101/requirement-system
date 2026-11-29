"""Package store, manifest, event and reject; the whole layer (plan Task 6.8, ingestion-layer-spec.md §4, §8.6, §8.7, D9)."""
import json
import threading

import pytest

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.ingestion.schemas import FileRecord, Manifest, RejectionReport
from reqagent.stores.objects import ObjectStore
from tests.ingestion import files as f

pytestmark = pytest.mark.docker


def worked_example():
    """The spec's six-file package, small: PRD, policy PDF, mock-up, Slack export, a macro spreadsheet, a call note."""
    return {"prd_v0.3.md": f.md(), "CP-17_v4.pdf": f.policy_pdf(), "mockup_policy_editor.png": f.png(),
            "slack_proj-genai-dlp.json": f.slack(), "pricing_calc.xlsm": f.xlsm(), "requirements.docx": f.docx()}


@pytest.fixture
def store(pg):
    return ObjectStore(pg)


@pytest.mark.spec("ingestion-layer-spec.md §7 hops 1-8")
def test_package_ingests_end_to_end(layer, store, case_id):
    res = layer.ingest(*f.submission(worked_example(), case_id=case_id))
    assert res.status == "partial"
    man = res.manifest
    assert man.counts.model_dump() == {"accepted": 5, "quarantined": 0, "rejected": 1, "incomplete_coverage": 0}
    lines = {x.file_name: x for x in man.files}
    assert lines["pricing_calc.xlsm"].status == "rejected" and lines["pricing_calc.xlsm"].reason == "unsafe_content"
    assert all(x.status == "accepted" and x.coverage_complete for n, x in lines.items() if n != "pricing_calc.xlsm")
    prefix = f"s3://reqagent-packages/{case_id}/pkg-2026-10-15-0007/"
    assert man.storage == prefix and man.pipeline_version == "ingest-1.0.0"
    stored = store.list(prefix)
    assert prefix + "manifest.json" in stored and prefix + "rejection_report.json" in stored
    assert sum(k.startswith(prefix + "originals/") for k in stored) == 5 and sum(k.startswith(prefix + "parts/") for k in stored) == 5
    assert Manifest.model_validate_json(store.get(prefix + "manifest.json")) == man
    slack = FileRecord.model_validate_json(store.get(prefix + lines["slack_proj-genai-dlp.json"].record_key))
    assert slack.original_key == ids.original_key(case_id, "pkg-2026-10-15-0007", slack.artifact_id, "json")
    assert slack.record_key == lines["slack_proj-genai-dlp.json"].record_key and slack.guardrails.verdict == "pass_with_quarantine"
    assert store.get(slack.original_key) == f.slack()
    assert "Priya" not in man.model_dump_json() and "priya.n@" not in store.get(prefix + lines["prd_v0.3.md"].record_key).decode()
    assert [e.body["package_id"] for e in layer.events] == ["pkg-2026-10-15-0007"]


@pytest.mark.spec("ingestion-layer-spec.md §8.6 manifest last")
def test_manifest_last(layer, store, case_id, monkeypatch):
    written = []
    real = ObjectStore.put
    monkeypatch.setattr(ObjectStore, "put", lambda self, key, data, **kw: (written.append(key), real(self, key, data, **kw))[1])
    layer.ingest(*f.submission(worked_example(), case_id=case_id))
    package_writes = [k for k in written if k.startswith("s3://reqagent-packages/")]
    assert package_writes[-1].endswith("/manifest.json") and sum(k.endswith("manifest.json") for k in written) == 1


@pytest.mark.spec("ingestion-layer-spec.md §4 event to the orchestrator")
def test_event_fields_match_spec(layer, case_id):
    res = layer.ingest(*f.submission(worked_example(), case_id=case_id))
    [env] = layer.events
    assert env == res.event and env.schema_ == "reqagent.ingest.package_ingested/1.0" and env.produced_by == "upload_s3@1.0.0"
    assert env.case_id == case_id and env.package_id == "pkg-2026-10-15-0007" and env.trace_id == res.trace_id
    body = m.PackageIngested.model_validate(env.body)
    assert body.status == "partial" and body.manifest_key == ids.manifest_key(case_id, "pkg-2026-10-15-0007")
    assert set(env.body) == {"event", "case_id", "package_id", "status", "manifest_key", "occurred_at"}  # no content, only keys


def test_all_accepted_is_complete(layer, case_id):
    res = layer.ingest(*f.submission({"prd.md": f.md()}, case_id=case_id))
    assert res.status == "accepted" and res.event.body["status"] == "complete" and res.report is None


@pytest.mark.spec("ingestion-layer-spec.md §7 hop 8")
def test_rejection_report_lists_xlsm(layer, store, pg, case_id):
    res = layer.ingest(*f.submission(worked_example(), case_id=case_id))
    assert res.report == RejectionReport(package_id="pkg-2026-10-15-0007", case_id=case_id, rejected=[{
        "file_name": "pricing_calc.xlsm", "reason": "unsafe_content",
        "message": "This spreadsheet contains macros. Save it as .xlsx without macros and upload it again."}])
    assert RejectionReport.model_validate_json(store.get(f"s3://reqagent-packages/{case_id}/pkg-2026-10-15-0007/rejection_report.json")) == res.report
    [entry] = layer.packages.audit(case_id)
    assert entry.event == "file.rejected" and entry.reason == "unsafe_content" and entry.raised_by == "office@1.0.0"
    assert "VBA project found" in entry.detail


@pytest.mark.spec("D9")
def test_fully_rejected_package_emits_no_event(layer, store, case_id):
    res = layer.ingest(*f.submission({"pricing_calc.xlsm": f.xlsm(), "bad.pdf": f.zip_of({"a": b"a"})}, case_id=case_id))
    assert res.status == "rejected" and res.event is None and res.manifest is None and layer.events == []
    assert {r.file_name for r in res.report.rejected} == {"pricing_calc.xlsm", "bad.pdf"}
    assert not store.exists(ids.manifest_key(case_id, "pkg-2026-10-15-0007"))
    assert len(layer.packages.audit(case_id)) == 2
    assert res.rejected_event.event == "package.rejected"  # kept for audit; the orchestrator opens no run


def test_rejected_files_stay_in_staging(layer, store, case_id):
    res = layer.ingest(*f.submission({"pricing_calc.xlsm": f.xlsm(), "a.md": b"a\n"}, case_id=case_id))
    xlsm = next(x for x in res.registered.files if x.file_name == "pricing_calc.xlsm")
    assert store.exists(xlsm.staging_key)  # removed after 7 days by retention, not now
    a = next(x for x in res.registered.files if x.file_name == "a.md")
    assert not store.exists(a.staging_key)  # moved into the package


@pytest.mark.spec("ingestion-layer-spec.md §3 package_id: a resend is a retry")
def test_resend_same_package_id_is_retry(layer, case_id):
    first = layer.ingest(*f.submission(worked_example(), case_id=case_id))
    again = layer.ingest(*f.submission({"other.md": b"changed\n"}, case_id=case_id))  # same package_id, other content
    assert again.manifest == first.manifest and again.event == first.event and len(layer.events) == 1


def test_resend_with_empty_case_id_keeps_the_allocated_case(layer, pg, case_id):
    from reqagent.ingestion.layer import IngestionLayer

    sub = f.submission({"a.md": b"a\n"}, case_id=None, package_id=f"pkg-{case_id}")
    boom = IngestionLayer(pg, emit=lambda env: (_ for _ in ()).throw(ConnectionError("orchestrator down")))
    with pytest.raises(ConnectionError):
        boom.ingest(*sub)
    done = layer.ingest(*sub)
    assert done.case_id == done.registered.case_id and done.case_id.startswith("RC-2026-") and len(layer.events) == 1
    assert done.case_id == boom.gateway._sql("SELECT case_id FROM app.ingest_packages WHERE package_id = %s", (f"pkg-{case_id}",))[0]


@pytest.mark.spec("ingestion-layer-spec.md §8.6 a package without a manifest is incomplete and gets retried")
def test_crash_part_way_then_resend_completes(layer, store, case_id, monkeypatch):
    real = ObjectStore.put
    count = {"n": 0}

    def crashing(self, key, data, **kw):
        if key.startswith("s3://reqagent-packages/"):
            count["n"] += 1
            if count["n"] == 4:
                raise SystemExit("power cut")  # not an Exception: nothing may catch it
        return real(self, key, data, **kw)

    monkeypatch.setattr(ObjectStore, "put", crashing)
    with pytest.raises(SystemExit):
        layer.ingest(*f.submission(worked_example(), case_id=case_id))
    mkey = ids.manifest_key(case_id, "pkg-2026-10-15-0007")
    assert not store.exists(mkey) and layer.events == []
    assert any(k.startswith(f"s3://reqagent-packages/{case_id}/") for k in store.list(f"s3://reqagent-packages/{case_id}/"))
    monkeypatch.setattr(ObjectStore, "put", real)
    res = layer.ingest(*f.submission(worked_example(), case_id=case_id))
    assert store.exists(mkey) and res.status == "partial" and len(layer.events) == 1
    assert res.manifest.counts.accepted == 5
    for line in res.manifest.files:
        if line.record_key:
            FileRecord.model_validate_json(store.get(f"s3://reqagent-packages/{case_id}/pkg-2026-10-15-0007/{line.record_key}"))


def test_crash_after_manifest_before_event_resends_the_same_event(pg, ring, case_id):
    from reqagent.ingestion.layer import IngestionLayer

    sub = f.submission({"a.md": b"a\n"}, case_id=case_id)
    sent = []

    def flaky(env):
        sent.append(env)
        if len(sent) == 1:
            raise ConnectionError("orchestrator down")

    lay = IngestionLayer(pg, emit=flaky)
    with pytest.raises(ConnectionError):
        lay.ingest(*sub)
    lay.ingest(*sub)
    assert len(sent) == 2 and sent[0].message_id == sent[1].message_id and sent[0].body == sent[1].body


def test_concurrent_resends_ingest_once(layer, case_id):
    sub = f.submission({"a.md": b"a\n", "b.md": b"b\n"}, case_id=case_id)
    results, errors = [], []

    def go():
        try:
            results.append(layer.ingest(*sub))
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=go) for _ in range(3)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert errors == [] and len(layer.events) == 1 and len({r.event.message_id for r in results}) == 1


def test_duplicate_across_packages_skipped(layer, case_id):
    layer.ingest(*f.submission({"prd.md": f.md()}, case_id=case_id, package_id="pkg-a"))
    res = layer.ingest(*f.submission({"prd_copy.md": f.md(), "new.md": b"new\n"}, case_id=case_id, package_id="pkg-b"))
    lines = {x.file_name: x for x in res.manifest.files}
    assert "prd_copy.md" not in lines  # skipped: the case already holds it; the registered package says where
    assert next(x for x in res.registered.files if x.file_name == "prd_copy.md").duplicate_of == "pkg-a/prd.md"
    assert res.status == "accepted" and res.manifest.counts.accepted == 1


@pytest.mark.spec("ingestion-layer-spec.md §3 zip")
def test_zip_files_reenter_gateway(layer, store, case_id):
    res = layer.ingest(*f.submission({"bundle.zip": f.zip_of({"docs/notes.md": b"# Notes\nblock it\n", "shot.png": f.png(),
                                                              "evil.pdf": f.zip_of({"x": b"x"})})}, case_id=case_id))
    lines = {x.file_name: x for x in res.manifest.files}
    assert lines["docs/notes.md"].status == "accepted" and lines["shot.png"].status == "accepted"
    assert lines["evil.pdf"].status == "rejected" and lines["evil.pdf"].reason == "type_mismatch"  # the Gateway's checks, again
    assert lines["bundle.zip"].status == "accepted"  # the archive itself: a record with no parts
    assert res.status == "partial"


def test_zip_nested_too_deep_rejected(layer, case_id):
    inner = f.zip_of({"deep.md": b"deep\n"})
    res = layer.ingest(*f.submission({"outer.zip": f.zip_of({"inner.zip": inner, "top.md": b"top\n"})}, case_id=case_id))
    lines = {x.file_name: x for x in res.manifest.files}
    assert lines["inner.zip"].status == "rejected" and lines["inner.zip"].reason == "unsafe_content"  # reported, not skipped
    assert lines["top.md"].status == "accepted" and "deep.md" not in lines


@pytest.mark.spec("plan 6.1 email attachments become files")
def test_email_attachments_become_files(layer, store, case_id):
    res = layer.ingest(*f.submission({"mail.eml": f.eml(attachment=b"# notes\nPilot in Q1\n")}, case_id=case_id))
    lines = {x.file_name: x for x in res.manifest.files}
    assert lines["mail.eml"].status == "accepted" and lines["notes.md"].status == "accepted"
    rec = FileRecord.model_validate_json(store.get(f"s3://reqagent-packages/{case_id}/pkg-2026-10-15-0007/{lines['notes.md'].record_key}"))
    assert "Pilot in Q1" in rec.parts[0].text


def test_malware_in_an_archive_rejects_the_whole_package(pg, ring, case_id):
    from reqagent.ingestion.layer import IngestionLayer

    events = []
    lay = IngestionLayer(pg, emit=events.append, scanner=lambda data: "flagged" if b"EICAR" in data else "clean")
    res = lay.ingest(*f.submission({"a.md": b"a\n", "b.zip": f.zip_of({"bad.txt": b"EICAR test\n"})}, case_id=case_id))
    assert res.status == "rejected" and events == [] and {r.reason for r in res.report.rejected} == {"malware"}


def test_quarantined_part_copied_to_quarantine_store(layer, store, case_id):
    res = layer.ingest(*f.submission({"slack.json": f.slack()}, case_id=case_id))
    keys = store.list(f"s3://reqagent-quarantine/{case_id}/")
    [key] = keys
    entry = json.loads(store.get(key))
    assert entry["part"]["text"] == f.INJECTION and entry["findings"][0]["rule"] == "instruction_to_ai"
    assert res.status == "accepted"  # one part quarantined, the file accepted (§7)


def test_package_of_only_duplicates(layer, store, case_id):
    """Every file is already in the case: nothing new to analyse and nothing wrong with the package. It is accepted,
    sends no event (no run for no new content) and writes no rejection report; each file says where the case holds it."""
    layer.ingest(*f.submission({"prd.md": f.md()}, case_id=case_id, package_id="pkg-a"))
    res = layer.ingest(*f.submission({"prd_again.md": f.md()}, case_id=case_id, package_id="pkg-b"))
    assert res.status == "accepted" and res.rejections == [] and res.report is None and res.rejected_event is None
    assert res.event is None and res.manifest is None and len(layer.events) == 1
    assert [x.duplicate_of for x in res.registered.files] == ["pkg-a/prd.md"]
    assert not store.exists(f"s3://reqagent-packages/{case_id}/pkg-b/rejection_report.json")
    assert layer.ingest(*f.submission({"prd_again.md": f.md()}, case_id=case_id, package_id="pkg-b")).status == "accepted"  # a resend
