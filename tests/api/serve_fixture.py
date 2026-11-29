"""The API serving the fixture case (RC-2026-0142 waiting for review) with a fake system, for the UI smoke test and
screenshots. It empties the test database named by REQAGENT_TEST_DB first.
Run: REQAGENT_TEST_DB=reqagent_test_api uv run python -m tests.api.serve_fixture --port 8010"""
import sys

from reqagent.stores import db
from tests.api import fixture_case as fx
from tests.conftest import TEST_DB, clean


def seeded_system():
    db.migrate(TEST_DB)
    pool = db.open_pool(TEST_DB)
    clean(pool)
    system = fx.system(pool)
    fx.seed(pool, system.objects)
    return system


if __name__ == "__main__":
    import uvicorn

    from reqagent.api.app import create_app

    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8010
    uvicorn.run(create_app(seeded_system(), jaeger=fx.Jaeger()), host="127.0.0.1", port=port)
