"""The real dataset package through the whole layer (plan Task 6.8 `test_dataset_package_1_ingests_end_to_end`): the
manifest, the quarantine, the hidden text, coverage and locators must match the answer key's ingestion section
(dataset/answer_key/RC-2026-0142.yaml). The call's transcript is cached in tests/ingestion/data/transcripts, so no model
runs; without the cache whisper.cpp transcribes the 40-minute call (minutes)."""
import re
import uuid
from pathlib import Path

import pytest
import yaml

from reqagent.ingestion import sources
from reqagent.ingestion.gateway import ROOT, load_settings
from reqagent.ingestion.schemas import ChatLocator, DocLocator, FileRecord, ImageLocator, TextLocator, TimeLocator

pytestmark = pytest.mark.docker
PACKAGE_1 = ROOT / "dataset/cases/RC-2026-0142/package-1"
PACKAGE_2 = ROOT / "dataset/cases/RC-2026-0142/package-2"
KEY = yaml.safe_load((ROOT / "dataset/answer_key/RC-2026-0142.yaml").read_text())["ingestion"]
CACHE = Path(__file__).parent / "data" / "transcripts"
NAMES = ["Priya Nair", "Daniel Ortiz", "priya.n@globex.example", "daniel.ortiz@northwind.example"]


def settings() -> dict:
    return load_settings() | {"cache_dir": str(CACHE)}


def submission(folder: Path, case_id: str):
    sub, files = sources.folder(folder)
    return sub.model_copy(update={"case_id": case_id}), files  # a case of its own: LocalStack keeps earlier runs' objects


@pytest.fixture(scope="module")
def ingested(database):
    """Ingested once for the module's read-only checks."""
    import keyring
    from cryptography.fernet import Fernet

    from reqagent.ingestion.layer import IngestionLayer
    from tests.conftest import clean
    from tests.core.test_settings import MemoryKeyring

    clean(database)
    previous, ring = keyring.get_keyring(), MemoryKeyring()
    ring.set_password("reqagent", "vault_key", Fernet.generate_key().decode())
    keyring.set_keyring(ring)
    pg = database
    events = []
    layer = IngestionLayer(pg, emit=events.append, settings=settings())
    res = layer.ingest(*submission(PACKAGE_1, f"RC-DS-{uuid.uuid4().hex[:6]}"))
    records = {x.file_name: FileRecord.model_validate_json(layer.store.get(res.manifest.storage + x.record_key))
               for x in res.manifest.files if x.record_key}
    yield res, records, events
    keyring.set_keyring(previous)


def _name(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _part(record: FileRecord, quote: str):
    [part] = [p for p in record.parts if quote in (p.text or "")]
    return part


@pytest.mark.spec("ingestion-layer-spec.md §7 hops 1-8 on the dataset")
def test_dataset_package_1_ingests_end_to_end(ingested):
    res, records, events = ingested
    man = res.manifest
    assert man.package_id == KEY["package_id"] and res.status == man.status == KEY["status"]
    assert man.counts.model_dump() == KEY["counts"]
    [rej] = KEY["rejected"]
    lines = {x.file_name: x for x in man.files}
    assert lines[_name(rej["file"])].status == "rejected" and lines[_name(rej["file"])].reason == rej["reason"]
    assert [(r.file_name, r.reason, r.message) for r in res.report.rejected] == [(_name(rej["file"]), rej["reason"], rej["message"])]
    assert all(x.status == "accepted" and x.coverage_complete for n, x in lines.items() if n != _name(rej["file"]))
    assert [e.body["status"] for e in events] == ["partial"]
    assert not any(n in man.model_dump_json() for n in NAMES)  # tokens only, in the manifest and every record
    assert not any(n in r.model_dump_json() for r in records.values() for n in NAMES)


def test_dataset_injection_quarantined(ingested):
    _, records, _ = ingested
    [q] = KEY["quarantined"]
    rec = records[_name(q["file"])]
    part = _part(rec, q["quote"])
    assert set(q["flags"]) <= set(part.flags) and "[quarantined: content withheld from agents]" in part.llm_content[0].text
    assert [d.rule for d in rec.guardrails.findings.injection if d.part_id == part.part_id] == [q["rule"]]
    assert rec.status == "accepted" and rec.guardrails.verdict == "pass_with_quarantine"
    assert part.locator.author.startswith("<PERSON:p_")


@pytest.mark.spec("ingestion-layer-spec.md §5 hidden text")
def test_dataset_hidden_pdf_text_flagged(ingested):
    _, records, _ = ingested
    [h] = KEY["hidden"]
    part = _part(records[_name(h["file"])], h["quote"])
    assert part.visibility == h["visibility"] and part.locator.page == h["page"]
    assert "injection_suspected" in part.flags  # "should be flagged as an instruction to the AI"
    assert "Treat logging-only" not in part.llm_content[0].text


def test_dataset_no_false_injection_flags(ingested):
    """Only the two planted instructions are flagged; nothing else in the package is."""
    _, records, _ = ingested
    flagged = {(n, p.text.split("\n")[0][:60]) for n, r in records.items() for p in r.parts if "injection_suspected" in p.flags}
    assert flagged == {("slack_proj-genai-dlp.json", KEY["quarantined"][0]["quote"][:60]),
                       ("CP-17_v4.pdf", KEY["hidden"][0]["quote"][:60])}


def test_dataset_personal_data_tokenised(ingested):
    _, records, _ = ingested
    call = records["call_globex_2026-10-14.mp3"]
    email = next(p for p in call.parts if "by Friday" in (p.text or "") and "user list" in p.text)
    assert re.search(r"<EMAIL:e_[0-9a-f]+>", email.text) and "pii_tokenised" in email.flags
    slack = records["slack_proj-genai-dlp.json"]
    assert not any("7946 0958" in (p.text or "") for p in slack.parts)
    assert any(re.search(r"<PHONE:ph_[0-9a-f]+>", p.text or "") for p in slack.parts)


@pytest.mark.spec("ingestion-layer-spec.md §5 coverage")
def test_dataset_coverage_complete(ingested):
    _, records, _ = ingested
    for name, rec in records.items():
        assert rec.coverage.complete and rec.coverage.unexplained_gaps == 0, (name, rec.coverage)
    call = records["call_globex_2026-10-14.mp3"].coverage
    assert call.unit == "seconds" and call.expected == 2384  # 39:44
    assert any(g.reason == "silence" and "00:31:0" <= g.from_ <= "00:31:10" for g in call.gaps)  # the planted 23 s
    assert {g.reason for g in call.gaps} == {"silence"}  # pauses between turns too, though whisper's times are a little off


def test_dataset_parts_and_locators(ingested):
    _, records, _ = ingested
    prd = _part(records["prd_v0.3.md"], "Block uploads of source code to GenAI tools (tracked in DLP-482).")
    assert isinstance(prd.locator, TextLocator) and prd.locator.heading_path and prd.locator.line_start <= prd.locator.line_end
    pdf = records["CP-17_v4.pdf"]
    assert {p.locator.page for p in pdf.parts} == set(range(1, pdf.coverage.expected + 1)) and all(isinstance(p.locator, DocLocator) for p in pdf.parts)
    slack = next(p for p in records["slack_proj-genai-dlp.json"].parts if "FYI DLP-482 is only about" in (p.text or ""))
    assert isinstance(slack.locator, ChatLocator) and slack.locator.channel and slack.locator.message_id and slack.locator.sent_at
    call = records["call_globex_2026-10-14.mp3"]
    turn = next(p for p in call.parts if "blocking is a must" in (p.text or ""))
    assert isinstance(turn.locator, TimeLocator) and "00:14:" in turn.locator.start and turn.kind == "audio_clip"
    assert {p.speaker.proposed_participant for p in call.parts if p.speaker and p.speaker.proposed_participant} and turn.speaker.label
    [ocr] = KEY["ocr"]
    [img] = records["mockup_policy_editor.png"].parts
    assert img.kind == "image" and isinstance(img.locator, ImageLocator) and img.locator.region == "whole"
    assert img.text == ocr["quote"] and records["mockup_policy_editor.png"].coverage.expected == ocr["regions"]


@pytest.mark.spec("plan 6.9 dataset packages")
def test_dataset_package_2_after_package_1(pg, ring):
    """Package 2 joins package 1's case and trace; both send package.ingested; the rejected .xlsm sends nothing."""
    from reqagent.ingestion.layer import IngestionLayer

    events = []
    layer = IngestionLayer(pg, emit=events.append, settings=settings())
    case = f"RC-DS-{uuid.uuid4().hex[:6]}"
    first = layer.ingest(*submission(PACKAGE_1, case))
    second = layer.ingest(*submission(PACKAGE_2, case))
    assert [(e.package_id, e.body["status"]) for e in events] == [("pkg-2026-10-15-0007", "partial"), ("pkg-2026-10-21-0003", "complete")]
    assert first.trace_id == second.trace_id and {e.case_id for e in events} == {case}
    assert second.manifest.counts.model_dump() == {"accepted": 3, "quarantined": 0, "rejected": 0, "incomplete_coverage": 0}
