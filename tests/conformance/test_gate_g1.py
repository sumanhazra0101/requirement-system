"""Gate G1 (plan O.16): the orchestrator, run through every scenario against the fakes, exercises each of the master
sequence diagram's 32 arrows (docs/img/architecture-orchestrator.mmd), and logs no message the diagram doesn't have."""
from reqagent.stores import records as rec
from tests.conformance import spec_model as sm
from tests.conformance.scenario import load_scenario
from tests.conftest import clean
from tests.orchestrator.driver import drive, package_event, start

CASE = "RC-2026-0142"


def _closed():
    sc = load_scenario("approve_round1")
    sc.rounds[0].review.decision, sc.rounds[0].review.close_reason = "closed", "Customer paused the project."
    return sc


def _two_packages(pg):
    sc, layers, runner = start(pg, "package_during_review")
    runner.submit(package_event(sc, sc.packages[0]))
    runner.submit(package_event(sc, sc.packages[1]))
    while (p := runner.pending(CASE)) and p["kind"] == "review":
        runner.resume_with(CASE, layers.review_decision(p["round"], p["review_id"], p["run_id"]))


SCENARIOS = {"approved": lambda pg: drive(pg, "approve_round1"), "closed": lambda pg: drive(pg, _closed()),
             "three rounds": lambda pg: drive(pg, "revise_three_rounds"), "hold": lambda pg: drive(pg, "hold_round1"),
             "package during review": _two_packages}


def test_every_master_arrow_is_exercised_and_nothing_else(pg):
    logged = set()
    for name, run in SCENARIOS.items():
        clean(pg)
        run(pg)
        logged |= {e["type"] for e in rec.events_since(pg, CASE, 0)}
    arrows = sm.arrows()
    missing = [f"{a.n} {a.message}" for a in arrows if a.message not in logged]
    extra = sorted(logged - {a.message for a in arrows})
    assert (missing, extra) == ([], []), (missing, extra)
