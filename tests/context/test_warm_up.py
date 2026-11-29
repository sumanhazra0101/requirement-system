"""Warm-up (context-layer-spec.md C2; plan Task 7.2)."""
from datetime import date, datetime, timezone

import pytest

from reqagent.config.loader import load_config, load_policies
from reqagent.context import case_loader, warm_up
from reqagent.context import schemas as s
from reqagent.stores.case_memory import CaseMemory
from reqagent.stores.past_data import PastData
from tests.context import fixtures as fx
from tests.context.fakes import FakeEmbedder, MemoryObjects

ROOT = fx.__file__.rsplit("/tests/", 1)[0]
CONFIG, POLICIES = load_config(ROOT + "/config"), load_policies(ROOT + "/policies")
TODAY = date(2026, 10, 15)


@pytest.fixture
def mem(pg):
    m = CaseMemory(pg, FakeEmbedder())
    case_loader.load(fx.context_run().event, objects=MemoryObjects(fx.package_objects()), memory=m, release=CONFIG.release)
    return m


def warm(mem, pg, config=CONFIG):
    return warm_up.warm_up(fx.CASE, memory=mem, past_data=PastData(pg, FakeEmbedder()), config=config, policies=POLICIES, today=TODAY)


def test_brief_from_metadata_and_playbook(mem, pg):
    brief, warmed = warm(mem, pg)
    assert warmed.model_dump() == {"event": "case.warmed", "case_id": fx.CASE, "seeded_topics": 0}
    assert brief.playbook == "calls_to_brd_erd@1.0.0" and brief.product_area == "GenAI DLP"
    assert brief.account.company == "Globex"
    assert [(p.participant_id, p.role) for p in brief.participants] == [("pt_51c0e9", "CISO"), ("pt_2b81d4", "Director of Product")]
    assert brief.meetings[0].speaker_proposals == {"SPEAKER_1": "pt_2b81d4 (0.71)", "SPEAKER_2": "pt_51c0e9 (0.64)"}
    assert [(f.file, f.kind, f.parts) for f in brief.files] == [(fx.PRD, "text", 1), (fx.CALL, "audio", 8), (fx.SLACK, "chat", 3)]
    assert brief.files[1].duration == "39:44"
    assert brief.notes == ["First case for this account: no past data yet."]
    assert mem.get_brief(fx.CASE) == brief


def test_known_terms_two_sources(mem, pg):
    brief, _ = warm(mem, pg)
    assert brief.known_terms.from_glossary == ["DLP", "GenAI tool", "source code upload", "block", "warn", "Jira"]
    assert brief.known_terms.from_history == []


@pytest.mark.spec("architecture-overview.md §5.3")
def test_policy_index_has_pol_sec_017_and_pol_com_004(mem, pg):
    brief, _ = warm(mem, pg)
    assert {(p.policy_id, p.version) for p in brief.policy_index} == {("POL-SEC-017", "4"), ("POL-COM-004", "3")}


def test_past_data_history_capped_and_seeded(mem, pg):
    pd = PastData(pg, FakeEmbedder())
    keys = dict(case_id="RC-2026-0098", review_id="rev-1", account_id="crm-acc-00731", product_area="GenAI DLP",
                approved_at=datetime(2026, 7, 1, tzinfo=timezone.utc))
    for n in range(3):
        pd.add_requirement(s.PastRequirement(record_id=f"RC-2026-0098:FR-0{n}", req_id=f"FR-0{n}", statement=f"Requirement {n}.", **keys))
    small = CONFIG.model_copy(update={"playbook": CONFIG.playbook.model_copy(
        update={"settings": CONFIG.playbook.settings.model_copy(update={"brief_max_items": 2})})})
    brief, warmed = warm(mem, pg, small)
    assert brief.history.previous_cases == ["RC-2026-0098"]
    assert len(brief.history.approved_requirements) == 2
    assert warmed.seeded_topics == 2 and {t.status for t in brief.seeded_topics} == {"carried_over"}
    assert brief.notes == ["1 older history items are not in the brief (limit 2)."]  # counted, not kept


def test_later_case_brief_has_terms_open_questions_and_past_cases(mem, pg):
    pd = PastData(pg, FakeEmbedder())
    keys = dict(case_id="RC-2026-0098", review_id="rev-1", account_id="crm-acc-00731", product_area="GenAI DLP",
                approved_at=datetime(2026, 7, 1, tzinfo=timezone.utc), participant_ids=["pt_51c0e9"])
    pd.add_term(s.PastTerm(record_id="RC-2026-0098:task-1", term="Copilot Workspace plugin", meaning="A plugin.", **keys))
    pd.add_open_question(s.PastOpenQuestion(record_id="RC-2026-0098:T5-n1", question_id="T5-n1", question="Block or warn for interns?",
                                            **keys))
    brief, warmed = warm(mem, pg)
    assert brief.known_terms.from_history == ["Copilot Workspace plugin"]
    [h] = brief.seeded_topics
    assert (h.label, h.status, h.members[0].model_dump()) == (
        "T5-n1", "carried_over", {"item_id": "RC-2026-0098:T5-n1", "quote": "Block or warn for interns?"})
    assert [(p.participant_id, p.past_cases) for p in brief.participants] == [("pt_51c0e9", 1), ("pt_2b81d4", 0)]
