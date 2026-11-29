"""Working memory (context-layer-spec.md §4 L0; plan Task 3.4)."""
from reqagent.context import schemas as s
from reqagent.stores.working_memory import WorkingMemory

PLAN = s.WindowPlan(case_id="RC-2026-0142", window_count=2, excluded=s.Excluded(), signals=[],
                    windows=[s.Window(window_id="w01", file="a", part_ids=["p1"]), s.Window(window_id="w02", file="b", part_ids=["p2"])])
ITEM = s.PassOneItem(item_id="w01-i01", part_ids=["p1"], quote="x", kind="need", need=None, inputs={}, confidence=0.9)


def test_window_plan_items_and_progress(pg):
    wm = WorkingMemory(pg)
    assert wm.get_window_plan("run-1") is None
    wm.put_window_plan("run-1", PLAN)
    wm.set_progress("run-1", "RC-2026-0142", "pass_1")
    wm.put_items("run-1", "w01", [ITEM], dropped=2)
    assert wm.get_window_plan("run-1") == PLAN
    assert wm.done_windows("run-1") == {"w01"} and wm.get_items("run-1") == [ITEM]
    p = wm.get_progress("run-1")
    assert (p.stage, p.windows, p.items) == ("pass_1", {"total": 2, "done": 1, "failed": 0}, {"count": 1, "dropped_by_checks": 2})


def test_working_memory_cleared_at_run_end(pg):
    wm = WorkingMemory(pg)
    wm.put_window_plan("run-1", PLAN)
    wm.put_items("run-1", "w01", [ITEM], dropped=0)
    wm.set_progress("run-1", "RC-2026-0142", "done")
    wm.put_window_plan("run-2", PLAN)
    wm.clear("run-1")
    assert wm.get_window_plan("run-1") is None and wm.get_items("run-1") == [] and wm.get_progress("run-1") is None
    assert wm.get_window_plan("run-2") == PLAN  # another run is untouched
