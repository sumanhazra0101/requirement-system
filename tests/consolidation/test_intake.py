"""Intake (consolidation-layer-spec.md K1; plan Task 10.1)."""
import pytest

from reqagent.consolidation import Failed
from reqagent.consolidation.intake import intake
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.stores.case_memory import CaseMemory
from tests.consolidation import fixtures as fx

pytestmark = pytest.mark.spec("consolidation-layer-spec.md K1")


@pytest.fixture
def memory(pg):
    mem = CaseMemory(pg, fx.Embedder())
    fx.seed_memory(mem)
    return mem


def test_intake_round_1_dataset(pg, memory):
    got, sources = intake(fx.run_command(), memory=memory, objects=fx.objects())
    out = got.model_dump(mode="json")
    # The spec shows the ticket record only for DLP-517 ("an example value"); every live result carries its own.
    assert out["results"]["task-RC-2026-0142-live-0001"].pop("record_summary")["entity_id"] == "DLP-482"
    assert fx.drop_none(out) == fx.drop_none(fx.spec("K1 Intake#2"))
    assert [p.policy_id for p in sources.topic_policies["T4"]] == ["POL-SEC-017"] and sources.topic_policies["T9"] == []
    assert sources.parts["part_4be1c09d_e1_0042"].text.endswith("logging is not enough.")


def test_intake_reads_what_source_labels_are_made_of(pg, memory):
    """The call's date (case metadata) and duration (its file record in the package manifest), and the public page the
    research result cites: the documents label sources for people from them (K9)."""
    _, sources = intake(fx.run_command(), memory=memory, objects=fx.objects())
    assert sources.files == {fx.CALL: {"scheduled_at": "2026-10-14T16:00:00+00:00", "duration_s": 2384}}
    assert sources.pages[("task-RC-2026-0142-research-0001", "src-1-b3")]["blocks"][0]["text"] == "The Copilot Workspace plugin"


def test_missing_result_fails_internal_error(pg, memory):
    objects = fx.objects()
    del objects.objects[ids.result_key(fx.CASE, "task-RC-2026-0142-live-0002")]
    with pytest.raises(Failed) as e:
        intake(fx.run_command(), memory=memory, objects=objects)
    assert e.value.reason == ReasonCode.internal_error and "task-RC-2026-0142-live-0002" in e.value.detail


def test_task_not_closed_or_wrong_round_fails(pg, memory):
    cmd = fx.run_command()
    with pytest.raises(Failed, match="not closed"):
        intake(cmd.model_copy(update={"tasks": [cmd.tasks[0].model_copy(update={"status": "sent"})]}), memory=memory,
               objects=fx.objects())
    with pytest.raises(Failed, match="round"):
        intake(cmd.model_copy(update={"round": 2}), memory=memory, objects=fx.objects())


def test_open_questions_read_from_case_memory(pg, memory):
    """The command names the open question by ID only (D2); its topic and words come from case memory."""
    got, sources = intake(fx.run_command(), memory=memory, objects=fx.objects())
    t11 = next(t for t in got.topics if t.topic_id == "T11")
    assert t11.open_question == "T11-n1" and t11.task_results == []
    assert [q.triggered_by.quote for q in sources.questions] == ["Do we block or only warn for contractors?"]


def test_failed_task_is_a_failed_result(pg, memory):
    cmd = fx.run_command()
    cmd = cmd.model_copy(update={"tasks": cmd.tasks[1:], "failed_tasks": [m.FailedTask(task_id=cmd.tasks[0].task_id, reason="tool_error")]})
    got, _ = intake(cmd, memory=memory, objects=fx.objects())
    assert got.results["task-RC-2026-0142-live-0001"].status == "failed"
    assert "task-RC-2026-0142-live-0001" in next(t for t in got.topics if t.topic_id == "T4").task_results


def test_a_rerun_from_an_earlier_round_is_still_known_when_reused(pg, memory):
    """A re-run's ID comes from the orchestrator (§4.8), with rerun_of only in the round that re-ran it. In a later round
    it is listed only in reused_task_ids; it must still count for its original task's topic."""
    import json

    from reqagent.core import ids
    from reqagent.core import messages as m

    objects = fx.objects()
    objects.put(ids.result_key(fx.CASE, fx.LIVE3), json.dumps(fx.live3_doc()).encode())
    base = fx.run_command(1)
    rerun = m.TaskRef(task_id=fx.LIVE3, status="answered", result_key=ids.result_key(fx.CASE, fx.LIVE3),
                      rerun_of="task-RC-2026-0142-live-0002")
    intake(base.model_copy(update={"tasks": base.tasks + [rerun]}), memory=memory, objects=objects)  # the round that re-ran it
    got, _ = intake(base.model_copy(update={"reused_task_ids": [fx.LIVE3]}), memory=memory, objects=objects)  # a later one
    assert fx.LIVE3 in next(t.task_results for t in got.topics if t.topic_id == "T7")


def test_a_failed_resend_unknown_to_case_memory_is_skipped(pg, memory):
    """§4.5 step 4: a failed task is sent again in a later round under a new ID. If it fails again it is listed only in
    failed_tasks, with no link to its original task; the original's failure already marks its topic, so it is skipped."""
    from reqagent.core import messages as m

    base = fx.run_command(1)
    cmd = base.model_copy(update={"failed_tasks": [m.FailedTask(task_id="task-RC-2026-0142-live-0009", reason="tool_unavailable")]})
    got, sources = intake(cmd, memory=memory, objects=fx.objects())
    assert "task-RC-2026-0142-live-0009" not in {t for topic in got.topics for t in topic.task_results}
