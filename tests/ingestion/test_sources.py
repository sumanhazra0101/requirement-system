"""Requirement Sources connectors (plan Task 6.1, ingestion-layer-spec.md §8.1)."""
import json
from datetime import datetime, timezone

import pytest

from reqagent.ingestion import sources
from reqagent.ingestion.schemas import PackageSubmission
from tests.ingestion import files as f

NOW = datetime(2026, 10, 15, 9, 12, 44, tzinfo=timezone.utc)
ACCOUNTS = {"crm-acc-00731": {"account_id": "crm-acc-00731", "company": "Globex", "industry": "Financial services", "region": "EMEA"}}
CALENDAR = {"cal-evt-88213": {"meeting_id": "mtg-2026-10-14-globex", "title": "Globex x Northwind", "scheduled_at": "2026-10-14T16:00:00Z",
                              "platform": "zoom", "participants": [
                                  {"name": "Priya Nair", "email": "priya.n@globex.example", "org": "Globex", "side": "customer", "role": "CISO"}]}}


def _form(**kw):
    return {"case_id": "RC-2026-0142", "classification": "internal", "consent_recording": True, "consent_external_model": True,
            "account_id": "crm-acc-00731", "product_area": "GenAI DLP",
            "calendar_event": {"file": "call.wav", "event_id": "cal-evt-88213"}, "files": ["prd.md", "call.wav"]} | kw


@pytest.mark.spec("ingestion-layer-spec.md §7 hop 0 -> hop 1")
def test_upload_form_becomes_submission():
    sub, files = sources.upload(_form(), {"prd.md": f.md(), "call.wav": b"RIFF"}, submitted_by="u-sub-1", accounts=ACCOUNTS,
                                calendar=CALENDAR, now=NOW)
    assert isinstance(sub, PackageSubmission) and sub.source == "upload" and sub.submitted_by == "u-sub-1"
    assert sub.consent.recording_consent and sub.consent.external_model_allowed and sub.case_id == "RC-2026-0142"
    assert sub.metadata.account.company == "Globex" and sub.metadata.product_area == "GenAI DLP"
    assert [p.name for p in sub.metadata.participants] == ["Priya Nair"] and sub.metadata.participants[0].source == "calendar"
    call = next(e for e in sub.files if e.file_name == "call.wav")
    assert call.meeting.meeting_id == "mtg-2026-10-14-globex" and call.meeting.participants == ["priya.n@globex.example"]
    assert call.declared_type == "audio/x-wav" and next(e for e in sub.files if e.file_name == "prd.md").size_bytes == len(f.md())


def test_upload_requires_submitter_role():
    with pytest.raises(PermissionError):
        sources.upload(_form(files=["prd.md"], calendar_event=None), {"prd.md": b"x"}, submitted_by="u-rev-1")
    with pytest.raises(ValueError):
        sources.upload(_form(files=["prd.md"], calendar_event=None), {"other.md": b"x"}, submitted_by="u-sub-1")


def test_folder(tmp_path):
    (tmp_path / "prd.md").write_bytes(f.md())
    (tmp_path / "slack.json").write_bytes(f.slack())
    header = {"package_id": "pkg-x", "case_id": "RC-2026-0142", "source": "upload", "submitted_by": "u-sub-1",
              "submitted_at": NOW.isoformat(), "consent": {"recording_consent": False, "external_model_allowed": False},
              "classification": "internal", "files": [{"file_name": "prd.md", "author": "u-1042"}, {"file_name": "slack.json"}]}
    (tmp_path / "package.json").write_text(json.dumps(header))
    sub, files = sources.folder(tmp_path)
    assert sorted(files) == ["prd.md", "slack.json"] and sub.files[0].author == "u-1042"
    assert sub.files[1].declared_type == "application/json" and sub.files[1].size_bytes == len(f.slack())


@pytest.mark.spec("plan 6.1 email")
def test_email_connector():
    raw = f.eml(attachment=b"# notes\n")
    sub, files = sources.email(raw, now=NOW)
    [entry] = sub.files
    assert sub.source == "email" and sub.submitted_by == "svc:source-email" and entry.declared_type == "message/rfc822"
    assert entry.source_uri == "email://m-001@northwind.example" and entry.author == "daniel.ortiz@northwind.example"
    assert entry.created_at == datetime(2026, 10, 15, 8, 0, tzinfo=timezone.utc) and files[entry.file_name] == raw
    assert {p.email for p in sub.metadata.participants} == {"daniel.ortiz@northwind.example", "priya.n@globex.example"}
    assert not sub.consent.external_model_allowed  # consent comes from the source's settings, never assumed


def test_crm_connector():
    record = {"record_id": "opp-77", "account": ACCOUNTS["crm-acc-00731"], "case_type": "customer_requirements",
              "notes": [{"author": "u-1042", "created_at": "2026-10-10T10:00:00Z", "text": "Customer wants blocking."}],
              "attachments": [{"file_name": "rfp.pdf", "source_uri": "crm://opp-77/rfp.pdf"}]}
    sub, files = sources.crm(record, {"rfp.pdf": f.policy_pdf()}, now=NOW)
    assert sub.source == "crm" and sub.metadata.account.account_id == "crm-acc-00731"
    assert sorted(files) == ["crm_notes_opp-77.md", "rfp.pdf"] and b"Customer wants blocking." in files["crm_notes_opp-77.md"]
    assert next(e for e in sub.files if e.file_name == "rfp.pdf").source_uri == "crm://opp-77/rfp.pdf"


def test_drive_connector(tmp_path):
    (tmp_path / "GenAI-DLP").mkdir()
    (tmp_path / "GenAI-DLP" / "prd_v0.3.md").write_bytes(f.md())
    sub, files = sources.drive([{"file_id": "1AbC", "path": "GenAI-DLP/prd_v0.3.md"}], root=tmp_path, now=NOW)
    assert sub.source == "drive" and sub.files[0].source_uri == "drive://1AbC" and files["prd_v0.3.md"] == f.md()
    with pytest.raises(ValueError):
        sources.drive([{"file_id": "x", "path": "../outside.md"}], root=tmp_path)


def test_each_connector_produces_valid_submission(tmp_path, pg, ring, case_id):
    """Each connector's output goes through the Gateway as it is."""
    from reqagent.ingestion.gateway import Gateway

    (tmp_path / "a.md").write_bytes(b"a\n")
    made = [sources.upload(_form(files=["prd.md"], calendar_event=None, case_id=case_id), {"prd.md": f.md()}, submitted_by="u-sub-1"),
            sources.email(f.eml(), case_id=case_id), sources.crm({"record_id": "r1", "notes": [{"text": "n"}]}, {}, case_id=case_id),
            sources.drive([{"file_id": "d1", "path": "a.md"}], root=tmp_path, case_id=case_id)]
    gw = Gateway(pg)
    for sub, files in made:
        reg = gw.register(sub.model_copy(update={"package_id": None}), files)
        assert reg.package.files and all(x.verdict == "pass" for x in reg.package.files), reg.package.files
