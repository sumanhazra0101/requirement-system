"""IDs and object keys, checked against the spec's own examples (plan Task 1.1)."""
import re
from datetime import date, datetime, timezone

import pytest

from reqagent.core import ids

SHA = "4be1c09d" + "0" * 56


def test_case_id_format_and_sequence():
    assert ids.case_id(2026, 142) == "RC-2026-0142"
    assert ids.case_id(2026, 143) == "RC-2026-0143"


def test_ids_match_spec_example_formats():
    assert ids.package_id(date(2026, 10, 15), 7) == "pkg-2026-10-15-0007"
    assert ids.run_id("RC-2026-0142", 1) == "run-RC-2026-0142-01"
    assert ids.task_id("RC-2026-0142", "live_system_verifier", 1) == "task-RC-2026-0142-live-0001"
    assert ids.task_id("RC-2026-0142", "external_research", 1) == "task-RC-2026-0142-research-0001"
    assert ids.task_id("RC-2026-0142", "precedent", 1) == "task-RC-2026-0142-past-0001"
    assert ids.policy_task_id("RC-2026-0142", 2) == "policy-RC-2026-0142-r2"
    assert ids.part_id(SHA, "e1", 42) == "part_4be1c09d_e1_0042"
    assert re.fullmatch(r"tr-[0-9a-f]{8}", ids.trace_id())
    assert re.fullmatch(r"msg-[0-9a-f]{8}", ids.message_id())


def test_otel_trace_id_is_stable_128_bit():
    a = ids.otel_trace_id("tr-4f1c2a9e")
    assert a == ids.otel_trace_id("tr-4f1c2a9e") and 0 < a < 2**128
    assert a != ids.otel_trace_id("tr-00000000")


def test_doc_id_has_no_version():
    assert ids.doc_id("brd", "RC-2026-0142") == "brd-RC-2026-0142"
    with pytest.raises(ValueError):
        ids.doc_id("prd", "RC-2026-0142")


def test_output_key_matches_spec_example():
    assert ids.output_key("RC-2026-0142", "brd", 1, "json") == "case/RC-2026-0142/outputs/brd_v1.json"
    assert ids.output_key("RC-2026-0142", "erd", "final", "pdf") == "case/RC-2026-0142/outputs/erd_final.pdf"
    assert ids.review_pack_key("RC-2026-0142", 1) == "case/RC-2026-0142/outputs/review_pack_v1.json"
    assert ids.provenance_key("RC-2026-0142", 1) == "case/RC-2026-0142/outputs/provenance_v1.json"


def test_other_keys_match_spec_examples():
    c, p, a = "RC-2026-0142", "pkg-2026-10-15-0007", "sha256:" + SHA
    assert ids.manifest_key(c, p) == "s3://reqagent-packages/RC-2026-0142/pkg-2026-10-15-0007/manifest.json"
    assert ids.staging_key(p, a) == f"s3://reqagent-staging/pkg-2026-10-15-0007/sha256-{SHA}"
    assert ids.record_key(a) == f"parts/sha256-{SHA}.json"
    assert ids.result_key(c, "task-RC-2026-0142-live-0001") == "case/RC-2026-0142/results/task-RC-2026-0142-live-0001.json"
    assert ids.checkpoint_key(c, "task-RC-2026-0142-live-0001", 1, "S1") == "case/RC-2026-0142/checkpoints/task-RC-2026-0142-live-0001/1-S1.json"
    at = datetime(2026, 10, 15, 9, 17, 30, tzinfo=timezone.utc)
    assert ids.snapshot_key(c, "DLP-482", at) == "case/RC-2026-0142/snapshots/DLP-482-2026-10-15T09-17-30Z.json"
    assert ids.page_key(c, "src-1") == "case/RC-2026-0142/pages/src-1.json"
    assert ids.draft_requirements_key(c, 1) == "case/RC-2026-0142/work/draft_requirements_r1.json"
