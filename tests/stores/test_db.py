"""Postgres connection, transactions and migrations (plan Task 3.1)."""
import pytest

from reqagent.stores import db
from tests.conftest import TEST_DB


def test_migrations_recorded(pg):
    with pg.connection() as conn:
        applied = [r[0] for r in conn.execute("SELECT name FROM app.schema_migrations ORDER BY name")]
    assert applied == sorted(p.name for p in db.MIGRATIONS.glob("*.sql"))


def test_migrate_is_idempotent(pg):
    db.migrate(TEST_DB)
    db.migrate(TEST_DB)
    with pg.connection() as conn:
        n = conn.execute("SELECT count(*) FROM app.schema_migrations").fetchone()[0]
    assert n == len(list(db.MIGRATIONS.glob("*.sql")))


def test_vector_extension_and_hnsw_index(pg):
    with pg.connection() as conn:
        conn.execute("CREATE TEMP TABLE v (id int, e vector(3))")
        conn.execute("CREATE INDEX ON v USING hnsw (e vector_cosine_ops)")
        conn.execute("INSERT INTO v VALUES (1, '[1,0,0]'), (2, '[0,1,0]'), (3, '[0.9,0.1,0]')")
        nearest = conn.execute("SELECT id FROM v ORDER BY e <=> '[1,0,0]' LIMIT 2").fetchall()
    assert [r[0] for r in nearest] == [1, 3]


def test_transaction_rolls_back_on_error(pg):
    with pytest.raises(RuntimeError):
        with db.transaction(pg) as conn:
            conn.execute("CREATE TABLE app.scratch (x int)")
            raise RuntimeError("boom")
    with pg.connection() as conn:
        assert conn.execute("SELECT to_regclass('app.scratch')").fetchone()[0] is None
