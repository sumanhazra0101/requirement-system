"""Docker Compose stack: Postgres with pgvector, LocalStack (S3), OpenTelemetry Collector, Jaeger (plan Task 0.4)."""
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
COLLECTOR = yaml.safe_load((ROOT / "otel" / "collector.yaml").read_text())
JAEGER = yaml.safe_load((ROOT / "jaeger" / "config.yaml").read_text())


def test_compose_services_and_limits():
    services = COMPOSE["services"]
    assert set(services) == {"postgres", "localstack", "otel-collector", "jaeger"}
    for name, svc in services.items():
        assert svc.get("mem_limit"), f"{name} has no memory limit"
        assert svc.get("healthcheck") or name == "otel-collector", f"{name} has no healthcheck"
    assert services["postgres"]["image"] == "pgvector/pgvector:0.8.7-pg18"
    assert services["localstack"]["image"] == "localstack/localstack:3.0"
    assert services["localstack"]["environment"]["SERVICES"] == "s3"


BUCKETS = {"reqagent-staging", "reqagent-packages", "reqagent-quarantine", "reqagent-security",
           "reqagent-cases", "reqagent-repository", "reqagent-archive"}


def test_localstack_creates_buckets_on_every_start():
    # LocalStack 3.0 community keeps no data across restarts, so the buckets are made by its start-up hook each time
    script = (ROOT / "docker" / "localstack" / "create-buckets.sh").read_text()
    assert {b for b in BUCKETS if f" {b}" in script} == BUCKETS


def test_collector_masks_and_queues_on_disk():
    procs = COLLECTOR["service"]["pipelines"]["traces"]["processors"]
    assert procs[0] == "memory_limiter" and "redaction" in procs and procs[-1] == "batch"
    red = COLLECTOR["processors"]["redaction"]
    assert red["allow_all_keys"] is False and "case_id" in red["allowed_keys"]
    assert "text" not in red["allowed_keys"] and "input.value" not in red["allowed_keys"]
    queue = COLLECTOR["exporters"]["otlp/jaeger"]["sending_queue"]
    assert queue["enabled"] and queue["storage"] == "file_storage"


def test_jaeger_memory_is_bounded():
    # a fixed number of traces, so Jaeger stays inside its memory limit however many runs send to it
    assert JAEGER["extensions"]["jaeger_storage"]["backends"]["traces"]["memory"]["max_traces"] > 0


@pytest.mark.docker
def test_init_creates_databases_and_vector():
    def psql(db, sql):
        return subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "reqagent", "-d", db, "-tAc", sql],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()

    for db in ("reqagent", "reqagent_test"):
        assert psql(db, "select extversion from pg_extension where extname='vector'") == "0.8.7"


@pytest.mark.docker
def test_buckets_exist_in_localstack():
    out = subprocess.run(["docker", "compose", "exec", "-T", "localstack", "awslocal", "s3", "ls"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert BUCKETS <= {line.split()[-1] for line in out.splitlines()}  # every bucket the start-up hook makes; others may exist
