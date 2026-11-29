"""Helpers behind the Makefile (`make up`, `make down`, `make fresh`, `make status`).

Tables come from the SQL migrations in src/reqagent/stores/migrations/, applied once each, in order.
LocalStack 3.0 keeps no files across restarts while Postgres keeps its records, so `make down` saves the
buckets to var/s3-snapshot/ and `make up` puts them back.
"""
import sys
from pathlib import Path

import psycopg

from reqagent.core.settings import Settings
from reqagent.stores import db
from reqagent.stores.objects import s3_client

SNAPSHOT = Path("var/s3-snapshot")


def ensure_database(url: str) -> None:
    server, name = url.rsplit("/", 1)
    with psycopg.connect(server + "/postgres", autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
            conn.execute(f'CREATE DATABASE "{name}"')
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")


def ensure_vault_key() -> bool:
    """The token vault's encryption key, created in the Keychain on the first run. True if it was created now."""
    from cryptography.fernet import Fernet

    from reqagent.core.settings import get_secret, set_secret

    if get_secret("vault_key"):
        return False
    set_secret("vault_key", Fernet.generate_key().decode())
    return True


def wipe_database(url: str) -> None:
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS app CASCADE")
        conn.execute("DROP SCHEMA IF EXISTS langgraph CASCADE")


def _buckets(s3, prefix):
    """The app's buckets (reqagent-packages, ...), never the tests' own (reqagent-test-packages, ...)."""
    return [b["Name"] for b in s3.list_buckets().get("Buckets", [])
            if b["Name"].startswith(prefix) and "-" not in b["Name"][len(prefix):]]


def _objects(s3, bucket):
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        yield from page.get("Contents", [])


def save_buckets(folder: Path, prefix: str = "reqagent-") -> int:
    s3, n = s3_client(), 0
    for bucket in _buckets(s3, prefix):
        for obj in _objects(s3, bucket):
            path = Path(folder) / bucket / obj["Key"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(s3.get_object(Bucket=bucket, Key=obj["Key"])["Body"].read())
            n += 1
    return n


def restore_buckets(folder: Path, prefix: str = "reqagent-") -> int:
    s3, n, folder = s3_client(), 0, Path(folder)
    for bucket_dir in sorted(p for p in folder.glob(f"{prefix}*") if p.is_dir()):
        if not _buckets(s3, bucket_dir.name):
            s3.create_bucket(Bucket=bucket_dir.name)
        have = {o["Key"] for o in _objects(s3, bucket_dir.name)}
        for path in sorted(p for p in bucket_dir.rglob("*") if p.is_file()):
            if (key := path.relative_to(bucket_dir).as_posix()) not in have:
                s3.put_object(Bucket=bucket_dir.name, Key=key, Body=path.read_bytes())
                n += 1
    return n


def empty_buckets(prefix: str = "reqagent-") -> int:
    s3, n = s3_client(), 0
    for bucket in _buckets(s3, prefix):
        keys = [{"Key": o["Key"]} for o in _objects(s3, bucket)]
        for i in range(0, len(keys), 1000):
            s3.delete_objects(Bucket=bucket, Delete={"Objects": keys[i:i + 1000]})
        n += len(keys)
    return n


def seed_past_data(pool, embedder) -> int:
    """The past data of the dataset's earlier, approved cases (dataset/cases/*/past_data.json), which the precedent
    agent searches. Written as the context layer writes approved records; loading twice keeps one copy."""
    import json
    from datetime import datetime

    from reqagent.context import schemas as s
    from reqagent.stores.past_data import PastData

    from reqagent.stores.case_memory import CaseMemory

    store, memory, n = PastData(pool, embedder), CaseMemory(pool, embedder), 0
    for path in sorted(Path("dataset/cases").glob("*/past_data.json")):
        case = json.loads((path.parent / "case.json").read_text())  # its classification decides who may read its records
        memory.put_case(s.StoredCase(case_id=case["case_id"], created_from=case["packages"][0], classification=case["classification"],
                                     metadata=case.get("metadata"), packages=case["packages"], l6_version="seed"))
        for r in json.loads(path.read_text())["records"]:
            f, local = r["fields"], r["doc_id"].rsplit("-", 2)[-2] + "-" + r["doc_id"].rsplit("-", 1)[-1]
            keys = dict(record_id=f"{f['case_id']}:{local}", case_id=f["case_id"], review_id=f"rev-{f['case_id']}-approved",
                        account_id=f.get("account_id"), product_area=f.get("product_area"),
                        approved_at=datetime.fromisoformat(f["decided_at"] + "T00:00:00+00:00"))
            if r["source_kind"] == "requirement":
                store.add_requirement(s.PastRequirement(req_id=local, statement=r["text"], **keys))
            elif r["source_kind"] == "open_question":
                store.add_open_question(s.PastOpenQuestion(question_id=local, question=r["text"], **keys))
            else:
                store.add_decision(s.PastDecision(feedback_id=local, type="edit", about={}, text=r["text"], **keys))
            n += 1
    return n


RETRIEVAL_PASS = 0.8  # recall@k a collection's golden queries must reach


def run_evals(pool, embedder) -> list[dict]:
    """Every built-in agent's golden set, replayed through its real shell with recorded tools and model answers (no
    model call), and every knowledge collection's golden queries through the retrieval pipeline. Each result is kept."""
    import json

    from reqagent.agents import evals as agent_evals
    from reqagent.agents.definitions import golden_items, load_definition, load_settings, load_templates
    from reqagent.agents.layer import BUILT_IN
    from reqagent.config.loader import load_config, load_policies
    from reqagent.knowledge import evals as retrieval_evals
    from reqagent.knowledge.collections import load_collections
    from reqagent.knowledge.store import KnowledgeIndex

    root = Path(__file__).resolve().parents[2]
    world = dict(config=load_config(root / "config"), settings=load_settings(), templates=load_templates(),
                 policies=load_policies(root / "policies"))
    rows = []
    for agent_id, cls in BUILT_IN.items():
        d = load_definition(agent_id)
        report = agent_evals.evaluate(cls, d, golden_items(d.evals.golden_set), **world)
        rows.append({"kind": "agent", "subject": agent_id, "result": report.result,
                     "scores": {"golden_set": report.golden_set, "thresholds": d.evals.thresholds,
                                "suites": {k: v.model_dump() for k, v in report.suites.items()}}})
    collections = load_collections()
    scored = retrieval_evals.run(retrieval_evals.pipeline_search(KnowledgeIndex(pool, embedder, collections)), collections)
    for name, r in scored.items():
        result = "missing" if r["status"] == "missing" else "pass" if r["recall_at_k"] >= RETRIEVAL_PASS else "fail"
        rows.append({"kind": "retrieval", "subject": name, "result": result,
                     "scores": r | {"pass_at": RETRIEVAL_PASS, "embedder": getattr(embedder, "model", type(embedder).__name__)}})
    rows += output_evals(pool)
    with pool.connection() as conn:
        for r in rows:
            conn.execute("INSERT INTO app.eval_results (kind, subject, result, scores) VALUES (%s, %s, %s, %s)",
                         (r["kind"], r["subject"], r["result"], json.dumps(r["scores"])))
    return rows


def record_output_eval(pool, case_id: str, out_dir: Path) -> list[dict]:
    """Score a case against its answer key, if it has one: kept in app.eval_results and saved as answer_key_eval.json."""
    import json

    rows = output_evals(pool, case_ids={case_id})
    for r in rows:
        with pool.connection() as conn:
            conn.execute("INSERT INTO app.eval_results (kind, subject, result, scores) VALUES (%s, %s, %s, %s)",
                         (r["kind"], r["subject"], r["result"], json.dumps(r["scores"])))
        (Path(out_dir) / case_id / "answer_key_eval.json").write_text(json.dumps(r["scores"], indent=1))
    return rows


def output_evals(pool, case_ids=None) -> list[dict]:
    """Each case that has an answer key and a published BRD, its output scored against the key (reqagent.answer_key)."""
    import yaml

    from reqagent import answer_key
    from reqagent.stores.objects import ObjectStore

    root = Path(__file__).resolve().parents[2]
    objects, rows = ObjectStore(pool), []
    for path in sorted((root / "dataset" / "answer_key").glob("*.yaml")):
        case_id = path.stem
        if case_ids is not None and case_id not in case_ids:
            continue
        if not objects.list(f"case/{case_id}/outputs/brd_v"):
            continue  # the case has not run here
        scored = answer_key.score(yaml.safe_load(path.read_text()), answer_key.collect(pool, objects, case_id))
        rows.append({"kind": "output", "subject": case_id, "result": scored["result"], "scores": scored})
    return rows


def main(action: str) -> None:
    url = Settings().database_url
    if action == "up":
        if ensure_vault_key():
            print("token vault key created in the macOS Keychain")
        ensure_database(url)
        print(f"files restored: {restore_buckets(SNAPSHOT)}")
        print(f"migrations applied: {db.migrate(url) or 'none, up to date'}")
    elif action == "fresh":
        if ensure_vault_key():  # a first run on a new machine has none yet
            print("token vault key created in the macOS Keychain")
        ensure_database(url)
        wipe_database(url)
        print(f"files deleted: {empty_buckets()}")
        print(f"migrations applied: {len(db.migrate(url))}")
    elif action == "seed":
        from reqagent.stores.embeddings import embedder

        pool = db.open_pool(url)
        print(f"past data records loaded: {seed_past_data(pool, embedder())}")
        pool.close()
    elif action == "evals":
        from reqagent.knowledge.embed import configured  # the knowledge index's own embedder, as indexing uses

        pool = db.open_pool(url)
        for r in run_evals(pool, configured()):
            print(f"eval {r['kind']} {r['subject']}: {r['result']}")
        pool.close()
    elif action == "save":
        print(f"files saved to {SNAPSHOT}: {save_buckets(SNAPSHOT)}")
    elif action == "status":
        with psycopg.connect(url) as conn:
            print("cases:", conn.execute("SELECT count(*) FROM app.cases").fetchone()[0])
        s3 = s3_client()
        print("files:", {b: sum(1 for _ in _objects(s3, b)) for b in _buckets(s3, "reqagent-")})
    else:
        sys.exit(f"unknown action {action}")


if __name__ == "__main__":
    main(sys.argv[1])
