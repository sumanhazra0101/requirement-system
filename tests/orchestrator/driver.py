"""Runs a scenario through the real orchestrator, with every layer a fake."""
from datetime import datetime, timezone

from reqagent.config.loader import load_config
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.envelope import Envelope
from reqagent.orchestrator.runner import Runner
from tests.conftest import TEST_DB
from tests.conformance.fakes import FakeLayers
from tests.conformance.scenario import Scenario, load_scenario

OPEN_RUNNERS: list = []  # closed after each test (tests/conftest.py)
CONFIG = load_config(__import__("pathlib").Path(__file__).resolve().parents[2] / "config")


def package_event(sc: Scenario, package_id: str, message_id: str | None = None) -> Envelope:
    """package.ingested in its envelope, as the ingestion layer sends it (architecture-overview.md §4.2 step 1)."""
    at = datetime(2026, 10, 15, 9, 14, 2, tzinfo=timezone.utc)
    body = m.PackageIngested(event="package.ingested", case_id=sc.case_id, package_id=package_id, status="partial",
                             manifest_key=ids.manifest_key(sc.case_id, package_id), occurred_at=at)
    default_id = "msg-" + __import__("hashlib").sha256(f"{sc.case_id}|{package_id}".encode()).hexdigest()[:8]
    return Envelope(schema="reqagent.ingest.package_ingested/1.0", message_id=message_id or default_id,
                    trace_id=sc.trace_id, package_id=package_id, case_id=sc.case_id, produced_by="upload_s3@1.0.0",
                    produced_at=at, body=body.model_dump(mode="json"))


def start(pool, scenario: str | Scenario, layers: FakeLayers | None = None, config=None):
    sc = load_scenario(scenario) if isinstance(scenario, str) else scenario
    layers = layers or FakeLayers(sc)
    runner = Runner(layers=layers, pool=pool, db_url=TEST_DB, config=config or CONFIG)
    OPEN_RUNNERS.append(runner)
    return sc, layers, runner


def drive(pool, scenario: str | Scenario, layers: FakeLayers | None = None, config=None):
    """Submit the scenario's package, then answer each review as the scenario says, until the case finishes."""
    sc, layers, runner = start(pool, scenario, layers, config)
    runner.submit(package_event(sc, sc.packages[0]))
    while pending := runner.pending(sc.case_id):
        if pending["kind"] == "hold":
            runner.resume_hold(sc.case_id, layers.hold_decision(pending))
        else:
            runner.resume_with(sc.case_id, layers.review_decision(pending["round"], pending["review_id"], pending["run_id"]))
    return sc, layers, runner


def sent(layers, kind=None):
    """Commands the fake layers received, in order (optionally only one type)."""
    return [c for c in layers.received if kind is None or isinstance(c, kind)]


def config_with(**changes):
    """A copy of the configuration with some limits changed, e.g. config_with(task_deadline_minutes={"precedent": 0.01})."""
    lim = CONFIG.limits
    task = lim.task.model_copy(update={k[5:]: v for k, v in changes.items() if k.startswith("task_")})
    thresholds = lim.thresholds.model_copy(update={k[11:]: v for k, v in changes.items() if k.startswith("thresholds_")})
    case = lim.case.model_copy(update={k[5:]: v for k, v in changes.items() if k.startswith("case_")})
    tool = lim.tool.model_copy(update={k[5:]: v for k, v in changes.items() if k.startswith("tool_")})
    round_ = lim.round.model_copy(update={k[6:]: v for k, v in changes.items() if k.startswith("round_")})
    return CONFIG.model_copy(update={"limits": lim.model_copy(update={"task": task, "thresholds": thresholds, "case": case,
                                                                      "tool": tool, "round": round_})})
