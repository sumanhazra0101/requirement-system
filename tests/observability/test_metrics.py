"""Per-step run metrics (latency, model usage, tool calls, cost, failures) and the watched signals, both read from
the shared records of a fixture case (plan Task 4.1; cost per step is a plan addition)."""
import json
from datetime import datetime
from pathlib import Path

import pytest
import yaml

from reqagent import cli
from reqagent.core.settings import Settings
from reqagent.observability import metrics
from reqagent.observability.signals import Signals
from tests.conftest import TEST_DB
from tests.observability import fixture_case as fx

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def case(pg):
    fx.seed(pg)
    return pg


def _step(report, step, task_id=None, run_id=fx.R1):
    run = next(r for r in report["runs"] if r["run_id"] == run_id)
    return next(s for s in run["steps"] if s["step"] == step and s["task_id"] == task_id)


def _run(report, run_id):
    return next(r for r in report["runs"] if r["run_id"] == run_id)


def test_step_latency_from_event_log(case):
    r = metrics.case_metrics(case, fx.CASE)
    ctx = _step(r, "context.run")
    assert (ctx["started_at"], ctx["ended_at"], ctx["duration_s"]) == (fx.t(0), fx.t(30), 30)
    assert (ctx["working_s"], ctx["waiting_s"], ctx["status"]) == (30, 0, "ok")


def test_waiting_on_people_kept_apart_from_working_time(case):
    r = metrics.case_metrics(case, fx.CASE)
    review = _step(r, "review.request")
    assert (review["kind"], review["waiting_s"], review["working_s"], review["status"]) == ("people", 3600, 0, "rejected")
    run = _run(r, fx.R1)
    assert (run["elapsed_s"], run["waiting_s"], run["working_s"]) == (4006, 3600, 406)


def test_failed_attempt_counted_with_its_reason(case):
    live = _step(metrics.case_metrics(case, fx.CASE), "agent.run", fx.LIVE1)
    assert (live["attempts"], live["retries"], live["failures"]) == (2, 1, ["deadline_missed"])
    assert (live["started_at"], live["ended_at"], live["status"]) == (fx.t(31), fx.t(340), "answered")
    past = _step(metrics.case_metrics(case, fx.CASE), "agent.run", fx.PAST1)
    assert (past["attempts"], past["retries"], past["failures"], past["status"]) == (1, 0, [], "not_found")


def test_model_and_tool_usage_per_step(case):
    r = metrics.case_metrics(case, fx.CASE)
    live = _step(r, "agent.run", fx.LIVE1)
    assert (live["llm_calls"], live["tool_calls"]) == (2, 3)
    cons = _step(r, "consolidation.run")
    assert (cons["llm_calls"], cons["tool_calls"]) == (4, 2)
    ctx = _step(r, "context.run")  # context.completed has no usage: the calls come from its step records' checks
    assert (ctx["llm_calls"], ctx["repairs"]) == (3, 1)


def test_tokens_and_cost_from_model_gateway_spans(case):
    r = metrics.case_metrics(case, fx.CASE, spans=fx.SPANS, prices=fx.PRICES)
    live = _step(r, "agent.run", fx.LIVE1)
    assert (live["tokens_in"], live["tokens_out"], live["repairs"]) == (2000, 500, 1)
    assert live["cost_usd"] == 0 and live["list_cost_usd"] == pytest.approx(0.00185)  # free tier: $0, list price shown
    cons = _step(r, "consolidation.run")
    assert cons["cost_usd"] == pytest.approx(0.018) and cons["list_cost_usd"] == pytest.approx(0.018)
    ctx = _step(r, "context.run")
    assert (ctx["tokens_in"], ctx["tokens_out"]) == (1000, 1000) and ctx["cost_usd"] == pytest.approx(0.003)
    assert r["totals"]["cost_usd"] == pytest.approx(0.021) and r["totals"]["list_cost_usd"] == pytest.approx(0.02285)
    assert _run(r, fx.R1)["cost_usd"] == pytest.approx(0.021)


def test_no_spans_means_tokens_and_cost_unknown(case):
    live = _step(metrics.case_metrics(case, fx.CASE), "agent.run", fx.LIVE1)
    assert live["tokens_in"] is None and live["cost_usd"] is None


def test_open_step_and_run_filter(case):
    r = metrics.case_metrics(case, fx.CASE, run_id=fx.R2)
    assert [x["run_id"] for x in r["runs"]] == [fx.R2]
    live3 = _step(r, "agent.run", fx.LIVE3, run_id=fx.R2)
    assert (live3["status"], live3["ended_at"], live3["duration_s"]) == ("open", None, None)
    assert _step(r, "context.revise", run_id=fx.R2)["duration_s"] == 10


def test_steps_without_run_are_case_level(case):
    publish = _step(metrics.case_metrics(case, fx.CASE), "publish.request", run_id=None)
    assert (publish["duration_s"], publish["status"]) == (3, "ok")


def test_cost_uses_model_price():
    assert metrics.cost(fx.PRICES, "m-paid", 1_000_000, 1_000_000) == (3.0, 3.0)
    assert metrics.cost(fx.PRICES, "m-paid", 2_000_000, 0) == (2.0, 2.0)
    assert metrics.cost(fx.PRICES, "m-free", 1_000_000, 1_000_000) == (0, 2.8)
    assert metrics.cost(fx.PRICES, "unknown", 10, 10) == (None, None)


def test_price_file_covers_every_configured_model():
    prices = metrics.load_prices()
    s = Settings(_env_file=None)
    for model in (s.llm_primary, s.llm_strong, s.llm_fallback, s.llm_offline):
        p = prices[model]
        assert {"input", "output", "tier", "source", "checked"} <= set(p), model
        datetime.strptime(str(p["checked"]), "%Y-%m-%d")
    assert prices[s.llm_offline]["input"] == prices[s.llm_offline]["output"] == 0
    assert yaml.safe_load((ROOT / "config" / "model_prices.yaml").read_text())["models"] == prices


def test_metrics_command(case, monkeypatch, capsys):
    monkeypatch.setenv("REQAGENT_DATABASE_URL", TEST_DB)
    monkeypatch.setenv("REQAGENT_JAEGER_URL", "http://127.0.0.1:9")  # nothing there: tokens and cost show as unknown
    assert cli.main(["metrics", fx.CASE, "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert {r["run_id"] for r in data["runs"]} == {fx.R1, fx.R2, None}
    assert cli.main(["metrics", fx.CASE, "--run", fx.R1]) == 0
    out = capsys.readouterr().out
    assert fx.LIVE1 in out and "deadline_missed" in out and fx.R2 not in out
    assert cli.main(["metrics", "RC-NOPE"]) == 1


# --- watched signals -----------------------------------------------------------------------------------------
NOW = fx.t(4111 + 400)  # past live-0003's deadline


def test_signals_from_records(case):
    s = Signals(case, now=NOW)
    assert [(x["run_id"], x["step"], x["task_id"]) for x in s.stuck_runs()] == [(fx.R2, "agent.run", fx.LIVE3)]
    misses = s.deadline_misses()
    assert misses["failed"] == {"agents": 1}
    assert [(x["step"], x["task_id"]) for x in misses["open"]] == [("agent.run", fx.LIVE3)]
    assert s.failures_by_reason() == {"deadline_missed": 1}
    assert s.quarantine_rate() == 0.25 and s.check_drop_rate() == 0.25
    waiting = s.waiting_on_people()
    assert waiting["decided_s"] == 3600 and waiting["open"] == []
    assert s.load() == {"runs_in_flight": 1, "tasks_in_flight": 1, "tasks_queued": 1}
    assert set(s.all()) == {"stuck_runs", "deadline_misses", "failures_by_reason", "quarantine_rate", "check_drop_rate",
                            "waiting_on_people", "load"}


def test_open_review_counts_as_waiting(case):
    with case.connection() as conn:
        conn.execute("DELETE FROM app.events WHERE type = 'review.decided'")
    waiting = Signals(case, now=fx.t(406 + 600)).waiting_on_people()
    assert waiting["open"] == [{"case_id": fx.CASE, "run_id": fx.R1, "step": "review.request", "waited_s": 600}]
