"""Stitch S1 (plan Task 6.9): the real ingestion layer replaces its fake in front of the real orchestrator. Every other
layer is still a fake. The orchestrator must do exactly what it does with the fake `package.ingested` envelope, and its
event log must hold the real envelope's IDs (architecture-overview.md §3 step 1, §4.2 step 1)."""
import uuid

import pytest

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.envelope import Envelope
from reqagent.ingestion.layer import IngestionLayer
from reqagent.stores import records as rec
from tests.conftest import clean
from tests.ingestion import files as f
from tests.ingestion.conftest import ring  # noqa: F401 - the fake Keychain with a vault key
from tests.ingestion.test_package_store import worked_example
from tests.orchestrator.driver import package_event, sent, start
from tests.orchestrator.test_runner import _other_case

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §3 step 1")]
SCENARIOS = ["approve_round1", "depends_on_loop"]


@pytest.fixture
def case():
    return f"RC-S1-{uuid.uuid4().hex[:6]}"  # a case of its own, so objects left in LocalStack by earlier runs never meet it


def _finish(runner, layers, sc):
    """Answer each review as the scenario says, as the driver does."""
    while (pending := runner.pending(sc.case_id)) and pending["kind"] == "review":
        runner.resume_with(sc.case_id, layers.review_decision(pending["round"], pending["review_id"], pending["run_id"]))


def _flow(pool, runner, layers, sc) -> dict:
    """What the orchestrator did, in terms that do not depend on which package it was given."""
    return {"commands": [type(c).__name__ for c in layers.received],
            "case": rec.transitions(pool, sc.case_id), "run": rec.transitions(pool, ids.run_id(sc.case_id, 1)),
            "events": [e["type"] for e in rec.events_since(pool, sc.case_id, 0)],
            "tasks": sorted((t["task_id"], t["state"]) for t in rec.tasks_for_case(pool, sc.case_id)),
            "case_state": (rec.get_case(pool, sc.case_id) or {}).get("state"), "pending": runner.pending(sc.case_id)}


def _real(pool, sc, files=None):
    _, layers, runner = start(pool, sc)
    ingestion = IngestionLayer(pool, emit=runner.submit)
    result = ingestion.ingest(*f.submission(files or worked_example(), case_id=sc.case_id, package_id=f"pkg-{sc.case_id}"))
    _finish(runner, layers, sc)
    return result, layers, runner


@pytest.mark.parametrize("name", SCENARIOS)
def test_g1_still_passes_with_real_s1(pg, ring, case, name):
    sc = _other_case(name, case)
    _, fake_layers, fake_runner = start(pg, sc)
    fake_runner.submit(package_event(sc, f"pkg-{case}"))
    _finish(fake_runner, fake_layers, sc)
    fake = _flow(pg, fake_runner, fake_layers, sc)
    clean(pg)
    result, layers, runner = _real(pg, sc)
    assert result.status == "partial"
    assert _flow(pg, runner, layers, sc) == fake


def test_real_envelope_ids_in_the_event_log(pg, ring, case):
    sc = _other_case("approve_round1", case)
    result, layers, runner = _real(pg, sc)
    env = result.event
    [logged] = [e for e in rec.events_since(pg, case, 0) if e["type"] == "package.ingested"]
    assert logged["message_id"] == env.message_id and logged["envelope"]["trace_id"] == env.trace_id
    assert logged["envelope"]["package_id"] == env.package_id == f"pkg-{case}"
    assert rec.get_case(pg, case)["trace_id"] == env.trace_id == result.trace_id  # the Gateway's trace is the case's trace
    assert {e["envelope"]["trace_id"] for e in rec.events_since(pg, case, 0)} == {env.trace_id}  # one case, one trace
    [cmd] = sent(layers, m.ContextRun)
    assert cmd.event == m.PackageIngested.model_validate(env.body)  # passed on unchanged (§4.2 step 2)
    assert sent(layers, m.ReviewRequest) and rec.get_case(pg, case)["state"] == "done"  # reached the review and approval


def test_port_contract_on_real_s1(pg, ring, case):
    """Ingestion's side of its port: one envelope, as architecture-overview.md §4.2 step 1 shows it."""
    from reqagent.core import schema_registry as reg

    result, _, _ = _real(pg, _other_case("approve_round1", case))
    env = Envelope.model_validate(result.event.model_dump(mode="json", by_alias=True))
    reg.load_all()
    assert reg.REGISTRY[env.schema_].model is m.PackageIngested
    spec = next(e.data for e in reg.spec_examples(["architecture-overview.md"]) if e.data.get("schema") == env.schema_)
    assert set(env.model_dump(by_alias=True)) == set(spec) and set(env.body) == set(spec["body"])
    assert env.produced_by == spec["produced_by"]


@pytest.mark.spec("D9")
def test_fully_rejected_package_opens_no_run(pg, ring, case):
    sc = _other_case("approve_round1", case)
    _, layers, runner = start(pg, sc)
    result = IngestionLayer(pg, emit=runner.submit).ingest(*f.submission({"pricing_calc.xlsm": f.xlsm()}, case_id=case))
    assert result.status == "rejected" and result.event is None
    assert layers.received == [] and rec.get_case(pg, case) is None and rec.events_since(pg, case, 0) == []


def test_event_redelivered_after_a_crash_opens_one_run(pg, ring, case):
    """The process dies after the orchestrator took the event but before ingestion recorded it; the resend delivers the
    same envelope again, and the orchestrator processes it once."""
    sc = _other_case("approve_round1", case)
    _, layers, runner = start(pg, sc)
    calls = []

    def submit_then_die(env):
        calls.append(env)
        runner.submit(env)
        if len(calls) == 1:
            raise SystemExit("killed")

    sub = f.submission(worked_example(), case_id=case, package_id=f"pkg-{case}")
    with pytest.raises(SystemExit):
        IngestionLayer(pg, emit=submit_then_die).ingest(*sub)
    IngestionLayer(pg, emit=submit_then_die).ingest(*sub)
    _finish(runner, layers, sc)
    assert len(calls) == 2 and calls[0].message_id == calls[1].message_id
    assert len(rec.runs_for_case(pg, case)) == 1 and len(sent(layers, m.ContextRun)) == 1
    assert rec.get_case(pg, case)["state"] == "done"
