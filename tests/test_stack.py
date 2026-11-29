"""The helpers behind `make up`, `make down` and `make fresh`."""
import pytest

from reqagent import stack
from reqagent.stores import db
from tests.conftest import TEST_DB

SCRATCH = TEST_DB.rsplit("/", 1)[0] + "/reqagent_test_stack"


@pytest.mark.docker
def test_wipe_drops_every_table_and_migrate_rebuilds_them():
    stack.ensure_database(SCRATCH)
    db.migrate(SCRATCH)
    with db.connect(SCRATCH) as conn:
        conn.execute("INSERT INTO app.cases (case_id, trace_id, state) VALUES ('RC-2026-9999', 't', 'collecting')")
        conn.commit()
    stack.wipe_database(SCRATCH)
    applied = db.migrate(SCRATCH)
    with db.connect(SCRATCH) as conn:
        assert conn.execute("SELECT count(*) FROM app.cases").fetchone()[0] == 0
    assert applied and applied[0].startswith("001_")


@pytest.mark.docker
def test_buckets_saved_on_down_come_back_on_up(tmp_path):
    s3 = stack.s3_client()
    bucket = "reqagent-stacktest"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="case/RC-1/a.json", Body=b'{"a": 1}')
    assert stack.save_buckets(tmp_path, prefix=bucket) == 1
    s3.delete_object(Bucket=bucket, Key="case/RC-1/a.json")  # what a LocalStack restart does
    assert stack.restore_buckets(tmp_path, prefix=bucket) == 1
    assert s3.get_object(Bucket=bucket, Key="case/RC-1/a.json")["Body"].read() == b'{"a": 1}'
    s3.delete_object(Bucket=bucket, Key="case/RC-1/a.json")
    s3.delete_bucket(Bucket=bucket)


@pytest.mark.docker
def test_fresh_also_empties_the_buckets():
    s3 = stack.s3_client()
    bucket = "reqagent-stacktest2"
    s3.create_bucket(Bucket=bucket)
    s3.put_object(Bucket=bucket, Key="x/y.json", Body=b"{}")
    assert stack.empty_buckets(prefix=bucket) == 1
    assert s3.list_objects_v2(Bucket=bucket).get("KeyCount", 0) == 0
    s3.delete_bucket(Bucket=bucket)


def test_the_earlier_cases_past_data_is_seeded_and_found(pg):
    """The precedent agent's past data comes from earlier approved cases: the dataset's RC-2026-0098 is loaded by
    `make seed`, so a later case for the same account finds its decisions."""
    from reqagent.context import schemas as s
    from reqagent.stores.embeddings import HashEmbedder
    from reqagent.stores.past_data import PastData

    assert stack.seed_past_data(pg, HashEmbedder()) == 14  # RC-2026-0098's 6 records and 8 from three decoy cases
    hit = PastData(pg, HashEmbedder()).lookup(s.PastDataQuery(account_id="crm-acc-00412", product_area="GenAI DLP"))
    assert hit.previous_cases == ["RC-2026-0098"] and len(hit.decisions) == 4  # the decoys are other accounts
    assert stack.seed_past_data(pg, HashEmbedder()) == 14  # again: the same records, not duplicates
    from reqagent.stores.case_memory import CaseMemory

    assert CaseMemory(pg, HashEmbedder()).get_case("RC-2026-0098").classification == "internal"  # so its records are readable


def test_evals_run_offline_and_are_stored_per_agent_and_collection(pg):
    """make seed runs the agents' golden sets (replayed, no model) and the retrieval golden queries, and keeps each result."""
    from reqagent.knowledge.embed import BagOfWordsEmbedder

    rows = stack.run_evals(pg, BagOfWordsEmbedder())
    agents = {r["subject"]: r for r in rows if r["kind"] == "agent"}
    assert set(agents) == {"precedent", "live_system_verifier", "external_research", "policy"}
    assert all(r["result"] == "pass" and r["scores"]["suites"] for r in agents.values())
    retrieval = {r["subject"]: r for r in rows if r["kind"] == "retrieval"}
    assert {"products", "compliance"} <= set(retrieval)  # a collection without indexed documents scores 0 and fails, it is not hidden
    with pg.connection() as conn:
        assert conn.execute("SELECT count(*) FROM app.eval_results").fetchone()[0] == len(rows)
