"""The flow-check report: which master arrows each layer configuration exercised, and whether its tests passed."""
from tests.conformance.spec_model import Arrow
from tests.flows.report import config_of, render

ARROWS = [Arrow(1, "ingestion", "orchestrator", "package.ingested"), Arrow(2, "orchestrator", "context", "context.run"),
          Arrow(3, "consolidation", "orchestrator", "consolidation.held")]


def _row(test, outcome, messages, state="done"):
    return {"test": test, "config": config_of(test), "outcome": outcome,
            "cases": [{"case_id": "RC-1", "state": state, "messages": messages, "transitions": []}]}


def test_config_comes_from_the_stitch_file():
    assert config_of("tests/conformance/test_stitch_s2.py::test_x") == "real context"
    assert config_of("tests/flows/test_all_fakes.py::test_y[approved]") == "all fakes"


def test_arrow_marked_by_outcome_and_unseen_arrows_listed_as_not_built():
    out = render([_row("tests/flows/test_all_fakes.py::a", "passed", ["package.ingested", "context.run"]),
                  _row("tests/conformance/test_stitch_s1.py::b", "failed", ["package.ingested"])], ARROWS)
    line = next(l for l in out.splitlines() if l.startswith("| 1 "))
    assert line.split("|")[5].strip() == "ok" and line.split("|")[6].strip() == "FAILED"
    assert "| 2 " in out and "consolidation.held" in out.split("## Not built yet")[1]
    assert "real ingestion | 0/1" in out  # tests passed per configuration


def test_message_outside_the_master_is_reported():
    out = render([_row("tests/flows/test_all_fakes.py::a", "passed", ["package.ingested", "made.up"])], ARROWS)
    assert "made.up" in out.split("## Messages not in the master diagram")[1]


def test_passing_test_wins_and_expected_failure_is_not_a_failure():
    out = render([_row("tests/conformance/test_stitch_s4.py::a", "passed", ["package.ingested"]),
                  _row("tests/conformance/test_stitch_s4.py::b", "xfailed", ["package.ingested", "consolidation.held"])], ARROWS)
    rows = {l.split("|")[4].strip(): l.split("|")[5].strip() for l in out.splitlines() if l.startswith("| ") and l[2].isdigit()}
    assert rows == {"package.ingested": "ok", "context.run": ".", "consolidation.held": "xfail"}
    assert out.split("## Failing tests")[1].strip() == "- none"
