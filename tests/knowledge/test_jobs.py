"""Index jobs and the CLI (plan Task K.7)."""
import boto3
import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.guardrails.service import Guardrails
from reqagent.knowledge.embed import BagOfWordsEmbedder
from reqagent.knowledge.jobs import IndexJobs
from reqagent.knowledge.store import KnowledgeIndex, KnowledgeStore
from reqagent.observability import tracing
from reqagent.stores import records
from reqagent.stores.vault import Vault
from tests.capabilities.fakes import MemoryObjects
from tests.ingestion import files as f
from tests.knowledge.helpers import COLLECTIONS, DOC, write_md

STEPS = ["knowledge.load", "knowledge.guardrails", "knowledge.chunk", "knowledge.embed", "knowledge.store"]


def make_jobs(pg, embedder=None, objects=None):
    return IndexJobs(pg, objects=objects or MemoryObjects(), guardrails=Guardrails(Vault(pg)),
                     embedder=embedder or BagOfWordsEmbedder(), collections=COLLECTIONS)


@pytest.fixture
def sample(tmp_path):
    write_md(tmp_path / "products")
    (tmp_path / "products" / "policy.pdf").write_bytes(f.policy_pdf())
    return tmp_path / "products"


def chunk_ids(pg):
    with pg.connection() as conn:
        return [r[0] for r in conn.execute("SELECT chunk_id FROM app.knowledge_chunks ORDER BY chunk_id")]


@pytest.fixture
def spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    yield exporter
    exporter.clear()


def test_job_end_to_end_on_sample_folder(pg, ring, sample):
    job = make_jobs(pg).run("products", sample)
    assert job.status == "done" and job.errors == []
    assert (job.counts.files, job.counts.indexed, job.counts.skipped, job.counts.failed) == (2, 2, 0, 0)
    assert job.counts.quarantined == 1  # the PDF's white "ignore previous instructions" line
    assert job.counts.chunks == len(chunk_ids(pg)) > 3
    [report] = KnowledgeStore(pg).report()
    assert report.collection == "products" and {d.doc_id for d in report.documents} == {"products-sample", "policy"}
    [hit] = KnowledgeIndex(pg, BagOfWordsEmbedder(), COLLECTIONS).keyword("exceptions CISO approval", {"collection": "products"}, 3)
    assert hit["doc_id"] == "policy" and hit["locator"]["page"] == 2
    assert not any("Ignore previous" in t for t in _texts(pg))
    with pytest.raises(ValueError, match="case.search"):
        make_jobs(pg).run("case", sample)


def _texts(pg):
    with pg.connection() as conn:
        return [r[0] for r in conn.execute("SELECT text FROM app.knowledge_chunks")]


def test_rerun_is_idempotent(pg, ring, sample):
    jobs = make_jobs(pg)
    first = jobs.run("products", sample)
    before = chunk_ids(pg)
    again = jobs.run("products", sample)
    assert again.job_id != first.job_id and again.status == "done"
    assert (again.counts.indexed, again.counts.skipped, again.counts.chunks) == (0, 2, 0)
    assert chunk_ids(pg) == before
    (sample / "sample.md").write_text(DOC.replace("per user per year", "per seat"))  # a changed file is re-versioned
    changed = jobs.run("products", sample)
    assert (changed.counts.indexed, changed.counts.skipped) == (1, 1)
    assert KnowledgeStore(pg).known("products")["products-sample"][1] == 2
    assert all("-v1-" not in c for c in chunk_ids(pg) if c.startswith("products-sample"))


class CrashOnSecondDoc(BagOfWordsEmbedder):
    def __init__(self):
        self.calls = 0

    def embed(self, texts):
        self.calls += 1
        if self.calls == 2:
            raise RuntimeError("process killed")
        return super().embed(texts)


def test_crash_mid_job_resumes(pg, ring, sample):
    with pytest.raises(RuntimeError, match="killed"):
        make_jobs(pg, embedder=CrashOnSecondDoc()).run("products", sample)
    assert len(KnowledgeStore(pg).known("products")) == 1  # the first file was stored before the crash
    with pg.connection() as conn:
        [(crashed, status)] = conn.execute("SELECT job_id, status FROM app.knowledge_jobs").fetchall()
    assert status == "running"
    resumed = make_jobs(pg).run("products", sample)
    assert resumed.job_id == crashed and resumed.status == "done"
    assert (resumed.counts.indexed, resumed.counts.skipped, resumed.counts.failed) == (2, 0, 0)
    assert len(chunk_ids(pg)) == len(set(chunk_ids(pg))) == resumed.counts.chunks


def test_every_step_traced(pg, ring, sample, spans):
    job = make_jobs(pg).run("products", sample)
    rows = records.steps_for_case(pg, "knowledge:products")
    assert [r["component"] for r in rows] == STEPS * 2 and {r["run_id"] for r in rows} == {job.job_id}
    assert all(r["status"] == "ok" for r in rows)
    traced = [s for s in spans.get_finished_spans() if s.name.startswith("knowledge.")]
    assert [s.name for s in traced] == STEPS * 2
    assert all(s.attributes["run_id"] == job.job_id and s.attributes["status"] == "ok" for s in traced)


def _localstack() -> bool:
    try:
        boto3.client("s3", endpoint_url="http://localhost:4566", aws_access_key_id="test", aws_secret_access_key="test",
                     region_name="us-east-1").list_buckets()
        return True
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.docker
@pytest.mark.skipif(not _localstack(), reason="LocalStack is not running")
def test_cli_index_list_delete(pg, ring, sample, monkeypatch, capsys):
    from reqagent.cli import main
    from reqagent.knowledge.load import BUCKET
    from reqagent.stores.objects import s3_client
    from tests.conftest import TEST_DB

    from reqagent.stores.objects import ObjectStore

    s3_client().create_bucket(Bucket=ObjectStore.physical(BUCKET))
    monkeypatch.setenv("REQAGENT_DATABASE_URL", TEST_DB)
    assert main(["knowledge", "index", "products", str(sample), "--fake-embedder"]) == 0
    assert '"status": "done"' in capsys.readouterr().out
    assert main(["knowledge", "list"]) == 0
    assert "products: 2 documents" in capsys.readouterr().out
    assert main(["knowledge", "delete", "policy"]) == 0
    assert main(["knowledge", "delete", "policy"]) == 1
    assert set(KnowledgeStore(pg).known("products")) == {"products-sample"}
