"""Postgres: the only database. Connection pool, transactions, and numbered SQL migrations."""
from contextlib import contextmanager
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

MIGRATIONS = Path(__file__).parent / "migrations"


def connect(url: str) -> psycopg.Connection:
    return psycopg.connect(url)


def _configure(conn: psycopg.Connection) -> None:
    register_vector(conn)


def open_pool(url: str, size: int = 5) -> ConnectionPool:
    return ConnectionPool(url, min_size=1, max_size=size, configure=_configure, open=True)


@contextmanager
def transaction(pool: ConnectionPool):
    """Commits on success, rolls back on any error."""
    with pool.connection() as conn, conn.transaction():
        yield conn


def migrate(url: str) -> list[str]:
    """Apply each migrations/NNN_*.sql once, in order. Returns the names applied now."""
    applied_now = []
    with connect(url) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS app")
        conn.execute("CREATE TABLE IF NOT EXISTS app.schema_migrations (name text PRIMARY KEY, applied_at timestamptz DEFAULT now())")
        done = {r[0] for r in conn.execute("SELECT name FROM app.schema_migrations")}
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name in done:
                continue
            with conn.transaction():
                conn.execute(path.read_text())
                conn.execute("INSERT INTO app.schema_migrations (name) VALUES (%s)", (path.name,))
            applied_now.append(path.name)
    return applied_now
