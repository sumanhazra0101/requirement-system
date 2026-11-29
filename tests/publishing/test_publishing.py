"""Publisher, document repository and case archive (plan Task 11.1; architecture-overview.md §4.9, §4.11)."""
import json
from pathlib import Path

import pytest

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.consolidation.render.json_doc import content_hash
from reqagent.publishing.archive import Archive
from reqagent.publishing.publisher import Publisher
from reqagent.publishing.repository import Repository
from reqagent.publishing.schemas import ArchiveManifest
from reqagent.stores.objects import AlreadyExists, ObjectStore
from tests.publishing import docs

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §4.9, §4.11")]
CASE = docs.CASE
BRD = ids.doc_id("brd", CASE)


@pytest.fixture
def objects(pg):
    return ObjectStore(pg)


@pytest.fixture
def publisher(pg, objects):
    return Publisher(pg, objects)


def _versions(pg, doc_id=BRD):
    return [(v.version, v.round, v.status, v.was) for v in Repository(pg).record(doc_id).versions]


def test_three_versions_kept_for_dataset(pg, objects, publisher):
    """Drafts of rounds 1 and 2, then the approval in round 2: three versions, each with its own file, link and hash."""
    first = publisher.publish(docs.request(docs.seed(objects, 1, round_=1)))
    second = publisher.publish(docs.request(docs.seed(objects, 2, round_=2), round_=2))
    docs.seed_approval(objects, round_=2)
    approved = publisher.publish(docs.request(docs.seed(objects, 2, round_=2), "approved", round_=2))
    assert all(isinstance(r, m.PublishCompleted) and not r.failed for r in (first, second, approved))
    record = Repository(pg).record(BRD)
    assert _versions(pg) == [(1, 1, "superseded", "draft"), (2, 2, "superseded", "draft"), (3, 2, "approved", None)]
    assert record.current == 3 and record.renditions == ["json", "md", "pdf"] and record.case_id == CASE
    assert [v.url for v in record.versions] == [f"docrepo://{CASE}/brd/v{n}" for n in (1, 2, 3)]
    assert len({v.content_sha256 for v in record.versions}) == 3
    for v in record.versions:
        stored = json.loads(objects.get(Repository(pg).files(BRD, v.version)["json"]))
        assert content_hash(stored) == stored["content_sha256"] == v.content_sha256


def test_approval_is_a_new_version_without_the_draft_watermark(pg, objects, publisher):
    """The user's decision and §4.11: the approved version is written from the approved draft, without the watermark."""
    outputs = docs.seed(objects, 1)
    publisher.publish(docs.request(outputs))
    docs.seed_approval(objects, round_=1)
    reply = publisher.publish(docs.request(outputs, "approved"))
    [brd] = [p for p in reply.published if p.kind == "brd"]
    assert (brd.version, brd.status, brd.url) == (2, "approved", f"docrepo://{CASE}/brd/v2")
    assert brd.content_sha256 != outputs[0].content_sha256
    files = Repository(pg).files(BRD, 2)
    doc = json.loads(objects.get(files["json"]))
    assert (doc["version"], doc["status"], doc["approval"]) == (2, "approved", {"approved_by_role": "requirement_owner",
                                                                               "approved_at": docs.DECIDED_AT, "round": 1})
    assert b"DRAFT" in objects.get(Repository(pg).files(BRD, 1)["pdf"]) and b"DRAFT" not in objects.get(files["pdf"])
    assert "APPROVED" in objects.get(files["md"]).decode() and doc["content_sha256"] in objects.get(files["md"]).decode()
    v2 = Repository(pg).record(BRD).versions[1]
    assert (v2.approved_by_role, v2.approved_at.isoformat()) == ("requirement_owner", "2026-10-17T11:30:00+00:00")
    assert objects.get(outputs[0].key) == objects.get(Repository(pg).files(BRD, 1)["json"])  # the draft itself is unchanged


def test_approval_without_a_recorded_decision_refused(objects, publisher):
    outputs = docs.seed(objects, 1, case="RC-2026-0901")  # S3 outlives each test's database: a case nobody approves
    reply = publisher.publish(docs.request(outputs, "approved"))
    assert reply.published == [] and {f["kind"] for f in reply.failed} == {"brd", "erd"}


def test_closed_version_keeps_the_final_files_hash(pg, objects, publisher):
    publisher.publish(docs.request(docs.seed(objects, 1)))
    final = docs.seed(objects, "final", "closed_not_approved")
    reply = publisher.publish(docs.request(final, "closed"))
    [brd] = [p for p in reply.published if p.kind == "brd"]
    assert (brd.version, brd.status, brd.content_sha256) == (2, "closed_not_approved", final[0].content_sha256)
    assert _versions(pg) == [(1, 1, "superseded", "draft"), (2, 1, "closed_not_approved", None)]
    again = publisher.publish(docs.request(final, "closed"))
    assert [(p.kind, p.version) for p in again.published] == [(p.kind, p.version) for p in reply.published]


def test_never_overwrite(pg, objects, publisher):
    outputs = docs.seed(objects, 1)
    first = publisher.publish(docs.request(outputs))
    retry = publisher.publish(docs.request(outputs))  # the same version again is a retry: no duplicate
    assert retry.published == first.published and len(Repository(pg).record(BRD).versions) == 1
    before = (Repository(pg).record(BRD), objects.get(Repository(pg).files(BRD, 1)["json"]))
    changed = docs.seed(objects, 1, round_=2)  # other content, also calling itself version 1
    reply = publisher.publish(docs.request(changed, version=1))
    assert reply.published == [] and [f["reason"] for f in reply.failed] == ["version_exists", "version_exists"]
    assert (Repository(pg).record(BRD), objects.get(Repository(pg).files(BRD, 1)["json"])) == before


def test_superseded_marked(pg, objects, publisher):
    publisher.publish(docs.request(docs.seed(objects, 1)))
    assert _versions(pg) == [(1, 1, "draft", None)] and Repository(pg).record(BRD).current == 1
    publisher.publish(docs.request(docs.seed(objects, 2, round_=2), round_=2))
    assert _versions(pg) == [(1, 1, "superseded", "draft"), (2, 2, "draft", None)] and Repository(pg).record(BRD).current == 2


def test_hash_mismatch_refused(objects, publisher):
    outputs = docs.seed(objects, 1)
    forged = [o.model_copy(update={"content_sha256": "0" * 64}) for o in outputs]
    reply = publisher.publish(docs.request(forged))
    assert reply.published == [] and {f["reason"] for f in reply.failed} == {"hash_mismatch"}


def test_unknown_destination_listed_as_failed(objects, publisher):
    reply = publisher.publish(docs.request(docs.seed(objects, 1), destinations=["document_repository", "wiki"]))
    assert [p.destination for p in reply.published] == ["document_repository"] * 2
    assert [(f["destination"], f["reason"]) for f in reply.failed] == [("wiki", "destination_not_configured")] * 2


def test_publisher_cannot_write_case_memory_or_past_data(pg, objects, publisher):
    """svc:publisher writes only the repository: its store refuses any other key, and a publish adds nothing elsewhere."""
    for key in (ids.output_key(CASE, "brd", 1, "json"), f"case/{CASE}/memory/T4.json", "s3://reqagent-archive/x"):
        with pytest.raises(PermissionError):
            publisher.store.put(key, b"{}")
    seeded = docs.seed(objects, 1)
    with pg.connection() as conn:
        before = {r[0] for r in conn.execute("SELECT key FROM app.objects")}
    publisher.publish(docs.request(seeded))
    with pg.connection() as conn:
        added = {r[0] for r in conn.execute("SELECT key FROM app.objects")} - before
        tables = {r[0] for r in conn.execute("SELECT DISTINCT table_name FROM information_schema.columns WHERE table_schema='app'")}
    assert added and all(k.startswith("s3://reqagent-repository/") for k in added)
    source = "\n".join(p.read_text() for p in Path("src/reqagent/publishing").glob("*.py"))
    for store in ("case_memory", "past_data", "working_memory", "indexes"):
        assert store not in source
    assert {"repo_documents", "repo_versions"} <= tables


def test_archive_once_read_only(pg, objects, publisher):
    outputs = docs.seed(objects, 1)
    docs.seed_pack(objects, 1)
    objects.put(ids.result_key(CASE, f"task-{CASE}-live-0001"), b'{"status": "answered"}', write_once=False)
    publisher.publish(docs.request(outputs))
    docs.seed_approval(objects)
    publisher.publish(docs.request(outputs, "approved"))
    cmd = m.ArchiveWrite(command="archive.write", case_id=CASE, final_status="done", final_outputs=outputs,
                         include=["all_rounds_outputs", "reviews", "revision_plans", "dispatches", "task_results", "snapshots",
                                  "run_records", "case_record"], classification="internal")
    archive = Archive(pg, objects)
    written = archive.write(cmd)
    assert (written.case_id, written.final_status, written.archive_key) == (CASE, "done", ids.archive_key(CASE))
    manifest = ArchiveManifest.model_validate_json(objects.get(written.archive_key + "manifest.json"))
    copied = {f.source for files in manifest.files.values() for f in files}
    assert {o.key for o in outputs} | {ids.review_pack_key(CASE, 1), ids.result_key(CASE, f"task-{CASE}-live-0001"),
                                       f"case/{CASE}/reviews/rev-{CASE}-r1.json"} <= copied
    [brd] = [d for d in manifest.documents if d.doc_id == BRD]
    assert brd.current == 2 and len(manifest.files["published"]) == 12  # 2 documents x 2 versions x 3 files
    for f in manifest.files["published"]:
        assert objects.get(f.key) == objects.get(f.source)
    assert set(manifest.missing) == {"dispatches", "run_records", "case_record"}
    # written once: a second write is answered from the first and copies nothing new
    objects.put(ids.result_key(CASE, f"task-{CASE}-live-0009"), b"{}", write_once=False)
    first_manifest = objects.get(written.archive_key + "manifest.json")
    assert archive.write(cmd.model_copy(update={"attempt": 2})) == written
    assert objects.get(written.archive_key + "manifest.json") == first_manifest
    assert objects.meta(f"archive/{CASE}/results/task-{CASE}-live-0009.json") is None
    # read-only: an archived file cannot be replaced
    with pytest.raises(AlreadyExists):
        objects.put(manifest.files["all_rounds_outputs"][0].key, b"changed")
    assert not hasattr(archive, "delete")


INCLUDE = ["all_rounds_outputs", "reviews", "revision_plans", "dispatches", "task_results", "snapshots", "run_records", "case_record"]


def _write(pg, objects, final_status, final_outputs, cmd_type=m.ArchiveWrite, **extra):
    cmd = cmd_type(command="archive.write", case_id=CASE, final_status=final_status, final_outputs=final_outputs, include=INCLUDE,
                   classification="internal", **extra)
    written = Archive(pg, objects).write(cmd)
    return ArchiveManifest.model_validate_json(objects.get(written.archive_key + "manifest.json"))


def test_archive_final_outputs_are_the_approved_version(pg, objects, publisher):
    """§4.9: an approved case's final outputs are the approved version (its own file and hash), not the round's draft,
    which is what the orchestrator names in archive.write."""
    outputs = docs.seed(objects, 1)
    publisher.publish(docs.request(outputs))
    docs.seed_approval(objects)
    approved = publisher.publish(docs.request(outputs, "approved"))
    manifest = _write(pg, objects, "done", [m.Output(kind=o.kind, key=o.key) for o in outputs])
    want = {p.kind: p.content_sha256 for p in approved.published}
    assert [(o.kind, o.content_sha256) for o in manifest.final_outputs] == [("brd", want["brd"]), ("erd", want["erd"])]
    for o in manifest.final_outputs:
        assert o.key.startswith(f"archive/{CASE}/repository/{o.kind}/v2/") and o.key.endswith(".json")
        assert json.loads(objects.get(o.key))["content_sha256"] == want[o.kind] and set(o.renditions) == {"md", "pdf"}
        assert all(objects.meta(k) for k in o.renditions.values())


def test_archive_final_outputs_of_a_closed_case_are_its_closed_version(pg, objects, publisher):
    publisher.publish(docs.request(docs.seed(objects, 1)))
    final = docs.seed(objects, "final", "closed_not_approved")
    publisher.publish(docs.request(final, "closed"))
    manifest = _write(pg, objects, "closed", [m.Output(kind=o.kind, key=o.key) for o in final])
    assert [o.content_sha256 for o in manifest.final_outputs] == [o.content_sha256 for o in final]
    assert all(o.key.startswith(f"archive/{CASE}/repository/") for o in manifest.final_outputs)


def test_archive_keeps_hold_decisions_with_the_reviews(pg, objects):
    hold = f"case/{CASE}/reviews/hold-{CASE}-r1-01-privacy_owner.json"
    objects.put(hold, b'{"event": "guardrail.review.decided"}', write_once=False)
    manifest = _write(pg, objects, "closed", [m.Output(kind="brd", key=ids.output_key(CASE, "brd", "final", "json"))])
    assert hold in {f.source for f in manifest.files["reviews"]}
    assert manifest.final_outputs[0].key == ids.output_key(CASE, "brd", "final", "json")  # nothing published: as named


def test_archive_writes_the_records_the_orchestrator_sends(pg, objects):
    """The run records, the case record and the dispatches are the orchestrator's; once archive.write carries them they
    are written into the archive, and only a section nobody sent is listed as missing."""
    class WithRecords(m.ArchiveWrite):
        run_records: list[dict]
        case_record: dict

    runs = [{"run_id": f"run-{CASE}-01", "state": "consolidated"}]
    manifest = _write(pg, objects, "done", [], WithRecords, run_records=runs, case_record={"case_id": CASE, "state": "done"})
    assert set(manifest.missing) == {"dispatches"}
    [f] = manifest.files["run_records"]
    assert (f.key, json.loads(objects.get(f.key))) == (f"archive/{CASE}/records/run_records.json", runs)
    assert json.loads(objects.get(manifest.files["case_record"][0].key))["state"] == "done"
