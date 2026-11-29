import pytest

from reqagent.core.settings import Settings

import os

# Each parallel line of work can use its own test database: REQAGENT_TEST_DB=reqagent_test_ingestion
TEST_DB = Settings(_env_file=None).database_url.rsplit("/", 1)[0] + "/" + os.environ.get("REQAGENT_TEST_DB", "reqagent_test")
# ...and its own buckets (reqagent-test-packages, ...), so parallel runs never overwrite each other's stored files
os.environ.setdefault("REQAGENT_OTLP_ENDPOINT", "")  # tests send no traces to the developer's Jaeger
os.environ.setdefault("REQAGENT_OUTPUTS_DIR", __import__("tempfile").mkdtemp(prefix="reqagent-outputs-"))  # never the repo's outputs/
os.environ.setdefault("REQAGENT_BUCKET_PREFIX", os.environ.get("REQAGENT_TEST_DB", "reqagent_test").replace("_", "-") + "-")


@pytest.fixture(scope="session")
def database():
    """The test database, freshly migrated once per test session."""
    from reqagent.stores import db

    with db.connect(TEST_DB) as conn:
        conn.execute("DROP SCHEMA IF EXISTS app CASCADE")
        conn.commit()
    db.migrate(TEST_DB)
    pool = db.open_pool(TEST_DB)
    yield pool
    pool.close()


def _empty_test_buckets() -> None:
    """Empty this test database's own buckets (prefixed, never the dev stack's), so no test reads another's objects."""
    prefix = os.environ.get("REQAGENT_BUCKET_PREFIX", "reqagent-")
    if prefix == "reqagent-":
        return
    try:
        from reqagent.stack import empty_buckets

        empty_buckets(prefix=prefix)
    except Exception:  # noqa: BLE001 - LocalStack not running: tests that need it say so themselves
        pass


def clean(pool) -> None:
    """Empty every app table and LangGraph's checkpoints, and this test database's buckets."""
    _empty_test_buckets()
    with pool.connection() as conn:
        tables = [r[0] for r in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'app' AND tablename <> 'schema_migrations'")]
        if tables:
            conn.execute("TRUNCATE " + ", ".join(f"app.{t}" for t in tables) + " RESTART IDENTITY CASCADE")
        graph = [r[0] for r in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'langgraph' AND tablename <> 'checkpoint_migrations'")]
        if graph:
            conn.execute("TRUNCATE " + ", ".join(f"langgraph.{t}" for t in graph))


@pytest.fixture
def pg(database):
    """A clean database for each test."""
    clean(database)
    return database


@pytest.fixture(autouse=True)
def _close_runners():
    yield
    from tests.orchestrator import driver

    while driver.OPEN_RUNNERS:
        driver.OPEN_RUNNERS.pop().close()


# --- flow check (`reqagent conformance --report`): record each conformance test's flow --------------------------
FLOW_OUT = os.environ.get("REQAGENT_FLOW_OUT")  # a JSON-lines file; off unless the report asked for it


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    if call.when == "call":
        rep = outcome.get_result()
        item._flow_outcome = "xfailed" if hasattr(rep, "wasxfail") else rep.outcome


@pytest.fixture(autouse=True)
def _record_flow(request):
    yield
    if not FLOW_OUT or "pg" not in request.fixturenames or not request.node.nodeid.startswith(("tests/conformance", "tests/flows")):
        return
    import json

    from tests.flows.report import config_of, snapshot

    row = {"test": request.node.nodeid, "config": config_of(request.node.nodeid),
           "outcome": getattr(request.node, "_flow_outcome", "error"), "cases": snapshot(request.getfixturevalue("database"))}  # pg is the same pool, already torn down here
    with open(FLOW_OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def pytest_sessionfinish(session):
    if not FLOW_OUT or not os.path.exists(FLOW_OUT):
        return
    import json
    from pathlib import Path

    from tests.conformance.spec_model import arrows
    from tests.flows.report import render

    rows = [json.loads(line) for line in open(FLOW_OUT)]
    Path(FLOW_OUT).with_suffix(".md").write_text(render(rows, arrows()))
