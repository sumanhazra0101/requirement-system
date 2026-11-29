"""Gateway and staging (plan Task 6.2, ingestion-layer-spec.md §8.2)."""
import pytest

from reqagent.ingestion.gateway import PackageRefused
from tests.ingestion import files as f

pytestmark = pytest.mark.docker


def _file(reg, name):
    return next(x for x in reg.package.files if x.file_name == name)


def _reason(reg, name):
    """A registered file says only pass or reject; the reason travels in its file_rejection (§7 hops 2 and 3b)."""
    return next((r.reason for r in reg.rejections if r.file_name == name), None)


@pytest.mark.spec("ingestion-layer-spec.md §8.2 type from the bytes")
def test_type_from_bytes_not_name(gateway, case_id):
    sub = f.submission({"CP-17_v4.pdf": f.zip_of({"a.md": b"# a"}), "logo.png": b"MZ\x90\x00" + b"\x00" * 60,
                        "prd.md": f.policy_pdf(javascript=True), "real.pdf": f.policy_pdf()}, case_id=case_id)
    reg = gateway.register(*sub)
    pdf = _file(reg, "CP-17_v4.pdf")
    assert pdf.detected_type == "application/zip" and pdf.verdict == "reject" and _reason(reg, "CP-17_v4.pdf") == "type_mismatch"
    assert _reason(reg, "logo.png") == "type_mismatch"
    assert _file(reg, "prd.md").detected_type == "application/pdf" and _reason(reg, "prd.md") == "type_mismatch"
    assert _file(reg, "real.pdf").verdict == "pass" and _file(reg, "real.pdf").adapter == "pdf"
    assert {r.file_name for r in reg.rejections} == {"CP-17_v4.pdf", "logo.png", "prd.md"}
    assert all(r.raised_by.startswith("gateway@") for r in reg.rejections)
    assert [w.file_name for w in reg.work] == ["real.pdf"]


def test_text_types_detected(gateway, case_id):
    sub = f.submission({"a.md": f.md(), "b.txt": b"plain\n", "c.json": f.slack(), "d.eml": f.eml(),
                        "e.docx": f.docx(), "g.xlsx": f.xlsx(), "h.xlsm": f.xlsm(), "i.png": f.png(), "j.zip": f.zip_of({"x.md": b"x"})},
                       case_id=case_id)
    reg = gateway.register(*sub)
    got = {x.file_name: (x.detected_type, x.adapter) for x in reg.package.files}
    assert got["a.md"] == ("text/markdown", "text") and got["b.txt"] == ("text/plain", "text")
    assert got["c.json"] == ("application/json", "chat_export") and got["d.eml"] == ("message/rfc822", "email")
    assert got["e.docx"][1] == got["g.xlsx"][1] == "office"
    assert got["h.xlsm"] == ("application/vnd.ms-excel.sheet.macroEnabled.12", "office")
    assert got["i.png"] == ("image/png", "image") and got["j.zip"] == ("application/zip", "zip")
    assert all(x.verdict == "pass" for x in reg.package.files)


def test_json_that_is_not_json_is_a_mismatch(gateway, case_id):
    reg = gateway.register(*f.submission({"c.json": b"just words\n"}, case_id=case_id))
    assert _reason(reg, "c.json") == "type_mismatch"


@pytest.mark.spec("ingestion-layer-spec.md §3 adapters and limits")
def test_limits_reject_with_reason(pg, ring, case_id):
    from reqagent.ingestion.gateway import Gateway, load_settings

    settings = load_settings()
    settings["adapters"]["text"]["max_mb"] = 0.0001  # about 100 bytes
    reg = Gateway(pg, settings=settings).register(*f.submission(
        {"big.md": b"x" * 500 + b"\n", "small.md": b"ok\n", "tool.bin": b"MZ" + b"\x00" * 100},
        declared={"tool.bin": "application/octet-stream"}, case_id=case_id))
    assert _reason(reg, "big.md") == "too_large" and _file(reg, "small.md").verdict == "pass"
    assert _reason(reg, "tool.bin") == "unsupported"
    assert next(r for r in reg.rejections if r.file_name == "big.md").detail.startswith("501 bytes")


def test_duplicate_file_skipped(gateway, case_id):
    reg = gateway.register(*f.submission({"a.md": b"same\n", "copy.md": b"same\n"}, case_id=case_id))
    dup = _file(reg, "copy.md")
    assert dup.verdict == "pass" and dup.staging_key is None and dup.duplicate_of == "pkg-2026-10-15-0007/a.md"
    assert dup.artifact_id == _file(reg, "a.md").artifact_id
    assert [w.file_name for w in reg.work] == ["a.md"] and reg.rejections == []


@pytest.mark.spec("D7")
def test_empty_case_id_allocated(gateway):
    reg = gateway.register(*f.submission({"a.md": b"a\n"}, case_id=None, package_id=None))
    assert reg.package.case_id.startswith("RC-2026-") and len(reg.package.case_id) == len("RC-2026-0001")
    assert reg.package.package_id.startswith("pkg-2026-10-15-")
    again = gateway.register(*f.submission({"a.md": b"a\n"}, case_id=None, package_id=None))
    assert again.package.case_id != reg.package.case_id and again.package.package_id != reg.package.package_id


def test_trace_id_reused_for_existing_case(gateway, case_id):
    one = gateway.register(*f.submission({"a.md": b"a\n"}, case_id=case_id, package_id="pkg-1"))
    two = gateway.register(*f.submission({"b.md": b"b\n"}, case_id=case_id, package_id="pkg-2"))
    other = gateway.register(*f.submission({"c.md": b"c\n"}, case_id=case_id + "x", package_id="pkg-3"))
    assert one.trace_id == two.trace_id != other.trace_id and one.trace_id.startswith("tr-")


def test_trace_id_from_the_orchestrators_case_record(gateway, pg, case_id):
    from reqagent.stores import records as rec

    rec.create_case(pg, case_id, "tr-0rch0001")
    assert gateway.register(*f.submission({"a.md": b"a\n"}, case_id=case_id)).trace_id == "tr-0rch0001"


@pytest.mark.spec("ingestion-layer-spec.md §6 model policy")
def test_restricted_sets_model_policy_none(gateway, case_id):
    def policy(**header):
        return gateway.register(*f.submission({"a.md": b"a\n"}, case_id=case_id, package_id=None, **header)).package.header.model_policy

    assert policy() == "external_allowed"
    assert policy(classification="restricted") == "none"
    assert policy(consent={"recording_consent": True, "external_model_allowed": False}) == "local_only"


def test_participants_tokenised_and_meetings_collected(gateway, case_id):
    reg = gateway.register(*f.submission({"call.wav": _wav()}, case_id=case_id, meeting_for="call.wav"))
    meta = reg.package.header.metadata
    priya, daniel = meta.participants
    assert priya.name.startswith("<PERSON:p_") and priya.email.startswith("<EMAIL:e_")
    assert priya.participant_id == "pt_" + priya.name[len("<PERSON:p_"):-1]
    assert priya.org == "Globex" and priya.side == "customer" and priya.role == "CISO"  # organisation and job stay
    assert "Priya" not in reg.package.model_dump_json()
    [meeting] = meta.meetings
    assert meeting.file == "call.wav" and meeting.participant_ids == [priya.participant_id, daniel.participant_id]
    [item] = reg.work
    assert item.hints.meeting_id == "mtg-2026-10-14-globex" and item.hints.participants[0].name == "Priya Nair"


def _wav(seconds: float = 0.5) -> bytes:
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * int(16000 * seconds))
    return buf.getvalue()


@pytest.mark.spec("ingestion-layer-spec.md §8.2 on failure")
def test_missing_recording_consent_rejects_whole_package(gateway, case_id):
    reg = gateway.register(*f.submission({"a.md": b"a\n", "call.wav": _wav()}, case_id=case_id,
                                         consent={"recording_consent": False, "external_model_allowed": False}))
    assert reg.package.package_verdict == "reject" and reg.work == []
    assert {x.file_name: x.verdict for x in reg.package.files} == {"a.md": "reject", "call.wav": "reject"}
    assert {r.file_name: r.reason for r in reg.rejections} == {"a.md": "no_consent", "call.wav": "no_consent"}


@pytest.mark.parametrize("header,why", [({"submitted_by": "u-nobody"}, "unknown submitter"),
                                        ({"submitted_by": "u-rev-1"}, "submitter role"),
                                        ({"source": "fax"}, "header")])
def test_package_refused(gateway, case_id, header, why):
    with pytest.raises(PackageRefused, match=why):
        gateway.register(*f.submission({"a.md": b"a\n"}, case_id=case_id, **header))


def test_file_without_bytes_refused(gateway, case_id):
    sub, files = f.submission({"a.md": b"a\n"}, case_id=case_id)
    with pytest.raises(PackageRefused, match="header"):
        gateway.register(sub, {})


def test_malware_moves_to_security_store(pg, ring, case_id):
    from reqagent.ingestion.gateway import Gateway
    from reqagent.stores.objects import ObjectStore

    eicar = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*\n"
    gw = Gateway(pg, scanner=lambda data: "flagged" if b"EICAR" in data else "clean")
    reg = gw.register(*f.submission({"a.md": b"a\n", "bad.txt": eicar}, case_id=case_id))
    assert reg.package.package_verdict == "reject" and reg.work == []
    bad = _file(reg, "bad.txt")
    assert bad.malware_scan == "flagged" and _reason(reg, "bad.txt") == "malware" and bad.staging_key.startswith("s3://reqagent-security/")
    assert ObjectStore(pg).get(bad.staging_key) == eicar
    assert _file(reg, "a.md").malware_scan == "clean"


def test_scan_off_marks_not_scanned_and_stages(gateway, pg, case_id):
    from reqagent.stores.objects import ObjectStore

    reg = gateway.register(*f.submission({"a.md": b"a\n"}, case_id=case_id))
    a = reg.package.files[0]
    assert a.malware_scan == "not_scanned" and a.staging_key.startswith("s3://reqagent-staging/pkg-2026-10-15-0007/sha256-")
    assert ObjectStore(pg).get(a.staging_key) == b"a\n"


@pytest.mark.spec("ingestion-layer-spec.md §8.2 permission on the case")
def test_submitter_needs_permission_on_an_existing_case(gateway, case_id):
    gateway.register(*f.submission({"a.md": b"a\n"}, case_id=case_id, package_id="pkg-1"))  # u-sub-1 opens the case
    with pytest.raises(PackageRefused, match="no permission on case"):
        gateway.register(*f.submission({"b.md": b"b\n"}, case_id=case_id, package_id="pkg-2", submitted_by="u-1042"))
    assert gateway.register(*f.submission({"c.md": b"c\n"}, case_id=case_id, package_id="pkg-3")).package.case_id == case_id
    assert gateway.register(*f.submission({"d.md": b"d\n"}, case_id=case_id, package_id="pkg-4", submitted_by="svc:source-email"))
    assert gateway.register(*f.submission({"e.md": b"e\n"}, case_id=case_id + "-new", package_id="pkg-5", submitted_by="u-1042"))


def test_resend_by_another_submitter_refused(layer, case_id):
    layer.ingest(*f.submission({"a.md": b"a\n"}, case_id=case_id))
    with pytest.raises(PackageRefused, match="no permission"):
        layer.ingest(*f.submission({"a.md": b"a\n"}, case_id=case_id, submitted_by="u-1042"))
