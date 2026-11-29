"""Prepare (context-layer-spec.md C3; plan Task 7.3)."""
from datetime import date

import pytest

from reqagent.config.loader import load_config, load_policies
from reqagent.context import case_loader, prepare, warm_up
from reqagent.stores.case_memory import CaseMemory
from reqagent.stores.past_data import PastData
from tests.context import fixtures as fx
from tests.context.fakes import FakeEmbedder, MemoryObjects

ROOT = fx.__file__.rsplit("/tests/", 1)[0]
CONFIG, POLICIES = load_config(ROOT + "/config"), load_policies(ROOT + "/policies")


def plan_for(pg, model_policy="external_allowed", config=CONFIG):
    mem = CaseMemory(pg, FakeEmbedder())
    case_loader.load(fx.context_run().event, objects=MemoryObjects(fx.package_objects(model_policy)), memory=mem, release=CONFIG.release)
    brief, _ = warm_up.warm_up(fx.CASE, memory=mem, past_data=PastData(pg, FakeEmbedder()), config=config, policies=POLICIES,
                               today=date(2026, 10, 15))
    return prepare.prepare(fx.CASE, mem.get_parts(fx.CASE), brief, config)


def test_duplicates_removed(pg):
    plan = plan_for(pg)
    assert [d.model_dump() for d in plan.excluded.duplicates] == [
        {"part_id": "part_77ad31f0_e1_0212", "duplicate_of": "part_77ad31f0_e1_0094"}]


def test_filler_marked_not_dropped(pg):
    plan = plan_for(pg)
    assert [n.model_dump() for n in plan.excluded.noise] == [{"part_id": "part_4be1c09d_e1_0040", "rule": "filler.audio_check"}]
    assert plan.excluded.quarantined == ["part_77ad31f0_e1_0118"]


def test_windows_cover_every_part_once(pg):
    plan = plan_for(pg)
    assert [(w.window_id, w.file) for w in plan.windows] == [("w01", fx.CALL), ("w02", fx.PRD), ("w03", fx.SLACK)]  # calls first
    own = [p for w in plan.windows for p in w.part_ids]
    excluded = {d.part_id for d in plan.excluded.duplicates} | {n.part_id for n in plan.excluded.noise} | set(plan.excluded.quarantined)
    assert len(own) == len(set(own)) and set(own) | excluded == {p for p in _all_parts()}
    assert plan.window_count == 3


def test_window_size_and_context_overlap(pg):
    small = CONFIG.model_copy(update={"playbook": CONFIG.playbook.model_copy(update={"settings": CONFIG.playbook.settings.model_copy(
        update={"window_max_parts": 3, "window_context_parts": 2})})})
    call = [w for w in plan_for(pg, config=small).windows if w.file == fx.CALL]
    assert [len(w.part_ids) for w in call] == [3, 3, 1]
    assert call[0].context_part_ids is None and call[1].context_part_ids == call[0].part_ids[-2:]


def test_signals_tagged(pg):
    sig = {(x.part_id, x.type, x.value, x.rule) for x in plan_for(pg).signals}
    assert ("part_4be1c09d_e1_0048", "entity_id", "DLP-482", "jira_key") in sig
    assert ("part_a91f03be_e1_0014", "entity_id", "DLP-482", "jira_key") in sig
    assert ("part_4be1c09d_e1_0063", "past_reference", "As we agreed", "as_we_agreed") in sig
    assert ("part_4be1c09d_e1_0101", "unknown_term", "Copilot Workspace", "not_in_known_terms") in sig
    assert not any(x[0] == "part_77ad31f0_e1_0118" for x in sig)  # quarantined parts get nothing


@pytest.mark.parametrize("policy", ["local_only", "none"])
def test_local_only_parts_never_enter_a_window(pg, policy):
    plan = plan_for(pg, policy)
    assert plan.windows == [] and plan.signals == [] and plan.excluded.quarantined == ["part_77ad31f0_e1_0118"]


def _all_parts():
    return [p["part_id"] for r in (fx.call_record(), fx.prd_record(), fx.slack_record()) for p in r["parts"]]
