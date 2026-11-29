"""Main path and approval: one test per arrow of the master sequence diagram (plan Task O.4).
Arrow numbers are the diagram's own autonumber numbers (plan Appendix E)."""
import pytest

from reqagent.core import messages as m
from reqagent.stores import records as rec
from tests.conformance import spec_model
from tests.orchestrator.driver import drive, package_event, sent, start
from tests.orchestrator.test_runner import _other_case

CASE, RUN1 = "RC-2026-0142", "run-RC-2026-0142-01"


@pytest.fixture
def approved(pg):
    return drive(pg, "approve_round1")


def _types(pool, case=CASE):
    return [e["type"] for e in rec.events_since(pool, case, 0)]


@pytest.mark.spec("arrow 1")
def test_a01_package_ingested_opens_run(pg, approved):
    assert rec.transitions(pg, RUN1)[0] == (None, "context_running")
    assert rec.transitions(pg, CASE)[0] == (None, "collecting")
    assert _types(pg)[0] == "package.ingested"


@pytest.mark.spec("arrow 2")
def test_a02_context_run_sent(approved):
    _, layers, _ = approved
    [cmd] = sent(layers, m.ContextRun)
    assert cmd.run_id == RUN1 and cmd.attempt == 1 and cmd.deadline is not None
    assert cmd.event.package_id == "pkg-2026-10-15-0007"


@pytest.mark.spec("arrow 3")
def test_a03_context_completed_records_tasks(pg, approved):
    tasks = {t["task_id"]: t for t in rec.tasks_for_case(pg, CASE)}
    assert tasks["task-RC-2026-0142-live-0002"]["depends_on"] == ["task-RC-2026-0142-research-0001"]
    _, _, runner = approved
    assert runner.state(CASE)["open_question_ids"] == ["T11-n1"]  # IDs only (D2)
    assert ("context_running", "agents_running") in rec.transitions(pg, RUN1)


@pytest.mark.spec("arrows 4-6")
def test_a04_06_independent_tasks_sent_together(approved):
    _, layers, _ = approved
    first_three = sent(layers, m.AgentRun)[:3]
    assert {c.task_id for c in first_three} == {"task-RC-2026-0142-live-0001", "task-RC-2026-0142-research-0001",
                                                 "task-RC-2026-0142-past-0001"}
    for c in first_three:
        assert c.limits.llm_calls > 0 and c.access_grant.startswith("grt-") and c.agent_task.task_id == c.task_id


@pytest.mark.spec("arrow 7")
def test_a07_agent_completed_records_result(pg, approved):
    tasks = {t["task_id"]: t for t in rec.tasks_for_case(pg, CASE)}
    assert tasks["task-RC-2026-0142-past-0001"]["state"] == "not_found"
    assert tasks["task-RC-2026-0142-live-0001"]["state"] == "answered"
    assert tasks["task-RC-2026-0142-live-0001"]["result_key"] == "case/RC-2026-0142/results/task-RC-2026-0142-live-0001.json"


@pytest.mark.spec("arrow 9")
def test_a09_consolidation_run_when_every_task_closed(pg, approved):
    _, layers, _ = approved
    order = [type(c) for c in layers.received]
    assert order.index(m.ConsolidationRun) > max(i for i, t in enumerate(order) if t is m.AgentRun)
    [cmd] = sent(layers, m.ConsolidationRun)
    assert {t.task_id for t in cmd.tasks} == {t["task_id"] for t in rec.tasks_for_case(pg, CASE)}
    assert cmd.open_questions == ["T11-n1"] and cmd.round == 1
    assert ("collecting", "consolidating") in rec.transitions(pg, CASE)


@pytest.mark.spec("arrow 14")
def test_a14_consolidation_completed_records_outputs(pg, approved):
    _, _, runner = approved
    s = runner.state(CASE)
    assert s["review_pack_key"] == "case/RC-2026-0142/outputs/review_pack_v1.json"
    assert ("consolidating", "publishing_draft") in rec.transitions(pg, CASE)


@pytest.mark.spec("arrows 15-16")
def test_a15_16_draft_published_before_review(approved):
    _, layers, _ = approved
    order = [type(c) for c in layers.received]
    draft = sent(layers, m.PublishRequest)[0]
    assert draft.mode == "draft" and order.index(m.PublishRequest) < order.index(m.ReviewRequest)
    assert {d.key for d in draft.documents} == {"case/RC-2026-0142/outputs/brd_v1.json", "case/RC-2026-0142/outputs/erd_v1.json"}


@pytest.mark.spec("arrow 17")
def test_a17_review_request_links_only(pg, approved):
    _, layers, _ = approved
    [req] = sent(layers, m.ReviewRequest)
    assert [p.url for p in req.published] == ["docrepo://RC-2026-0142/brd/v1", "docrepo://RC-2026-0142/erd/v1"]
    assert req.rounds_left == 2 and req.failed_tasks == [] and req.open_question_ids == ["T11-n1"]
    assert ("publishing_draft", "awaiting_review") in rec.transitions(pg, CASE)


@pytest.mark.spec("arrow 18")
def test_a18_review_decided_routes_by_decision(pg, approved):
    _, layers, _ = approved
    order = [type(c) for c in layers.received]
    assert order[order.index(m.ReviewRequest) + 1] is m.ContextUpdate  # approved -> arrow 23
    closed = _other_case("approve_round1", "RC-2026-0199")
    closed.rounds[0].review.decision, closed.rounds[0].review.close_reason = "closed", "Customer paused the project."
    _, closed_layers, _ = drive(pg, closed)
    order = [type(c) for c in closed_layers.received]
    assert order[order.index(m.ReviewRequest) + 1] is m.ConsolidationFinalize  # closed -> arrow 27
    # rejected -> arrow 19 (revision.plan) is proved with the revision rounds, plan task O.9


@pytest.mark.spec("arrows 23-24; §4.4: context.update only after approval, from the reviewer role")
def test_a23_24_context_update_only_after_approval_by_reviewer_role(pg):
    sc, layers, runner = start(pg, "approve_round1")
    runner.submit(package_event(sc, sc.packages[0]))
    pending = runner.pending(CASE)
    wrong = layers.review_decision(1, pending["review_id"], pending["run_id"]).model_copy(update={"role": "submitter"})
    with pytest.raises(PermissionError):
        runner.resume_with(CASE, wrong)
    assert rec.get_case(pg, CASE)["state"] == "awaiting_review" and not sent(layers, m.ContextUpdate)
    runner.resume_with(CASE, layers.review_decision(1, pending["review_id"], pending["run_id"]))
    [upd] = sent(layers, m.ContextUpdate)
    assert {o.key for o in upd.approved_outputs} == {"case/RC-2026-0142/outputs/brd_v1.json", "case/RC-2026-0142/outputs/erd_v1.json"}
    assert ("awaiting_review", "updating_context") in rec.transitions(pg, CASE)


@pytest.mark.spec("arrows 25-26")
def test_a25_26_approved_version_published(pg, approved):
    _, layers, _ = approved
    assert [p.mode for p in sent(layers, m.PublishRequest)] == ["draft", "approved"]
    assert ("updating_context", "publishing_final") in rec.transitions(pg, CASE)


@pytest.mark.spec("arrows 31-32")
def test_a31_32_archive_then_done(pg, approved):
    _, layers, _ = approved
    [arc] = sent(layers, m.ArchiveWrite)
    assert arc.final_status == "done"
    assert rec.transitions(pg, CASE)[-2:] == [("publishing_final", "archiving"), ("archiving", "done")]


@pytest.mark.spec("architecture-overview.md §3 flow table")
def test_flow_table_next_steps(pg, approved):
    """The logged messages follow the master's flow table, steps 1 to 17, on the approval path. Steps 4-5 are checked
    task by task: one agent.run and one agent.completed per task, each run before its own completion, and a waiting
    task's run only after every task it depends on has completed."""
    table = {s.step: s.messages for s in spec_model.flow_table()}
    expected = [msg for step in ("1", "2", "3", "6", "7", "7e–7f", "8", "9", "10", "11", "11a–11b", "16", "17")
                for msg in table[step]]
    events = rec.events_since(pg, CASE, 0)
    outside = [e["type"] for e in events if e["type"] not in ("agent.run", "agent.completed")]
    assert outside == expected
    pos = {(e["type"], e["envelope"]["body"]["task_id"]): i for i, e in enumerate(events) if e["type"].startswith("agent.")}
    tasks = {t["task_id"]: t for t in rec.tasks_for_case(pg, CASE)}
    assert len(pos) == 2 * len(tasks)
    for task_id, t in tasks.items():
        assert pos[("agent.run", task_id)] < pos[("agent.completed", task_id)]
        for dep in t["depends_on"]:
            assert pos[("agent.completed", dep)] < pos[("agent.run", task_id)]
    types = [e["type"] for e in events]
    assert types.index("context.completed") < min(p for p in pos.values()) and max(pos.values()) < types.index("consolidation.run")


@pytest.mark.spec("architecture-overview.md §4.4: every command carries attempt and a deadline (D12)")
def test_every_command_has_attempt_and_deadline(approved):
    _, layers, _ = approved
    for c in layers.received:
        if hasattr(c, "attempt"):
            assert c.attempt >= 1 and c.deadline is not None, type(c).__name__
