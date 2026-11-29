"""Past data (context-layer-spec.md §4 Past data; plan Task 3.5)."""
from datetime import datetime, timezone

from reqagent.context import schemas as s
from reqagent.stores.indexes import PastDataIndex
from reqagent.stores.past_data import PastData
from tests.context.fakes import FakeEmbedder

AT = datetime(2026, 7, 1, tzinfo=timezone.utc)
KEYS = dict(case_id="RC-2026-0098", review_id="rev-RC-2026-0098-r1", account_id="crm-acc-00731",
            product_area="GenAI DLP", approved_at=AT)


def test_add_get_and_lookup_by_exact_keys(pg):
    pd = PastData(pg, FakeEmbedder())
    pd.add_requirement(s.PastRequirement(record_id="RC-2026-0098:FR-01", req_id="FR-01",
                                         statement="Log uploads from internal tools.", **KEYS))
    pd.add_decision(s.PastDecision(record_id="RC-2026-0098:fb-r1-01", feedback_id="fb-r1-01", type="edit",
                                   about={"req_id": "FR-01"}, text="Logging is fine for internal tools.", **KEYS))
    pd.add_answer(s.PastAnswer(record_id="RC-2026-0098:T3-n1", question_id="T3-n1", question="Block or warn?",
                               answer="Block.", **KEYS))
    assert pd.get("RC-2026-0098:FR-01").statement == "Log uploads from internal tools."
    hit = pd.lookup(s.PastDataQuery(account_id="crm-acc-00731", participant_ids=[], product_area="GenAI DLP"))
    assert hit.previous_cases == ["RC-2026-0098"]
    assert [r.req_id for r in hit.approved_requirements] == ["FR-01"] and len(hit.decisions) == 1
    assert pd.lookup(s.PastDataQuery(account_id="crm-acc-99999", product_area="GenAI DLP")) == s.PastDataResult()


def test_first_case_lookup_is_empty(pg):
    """The spec's own example: on the first case for an account, every list is empty."""
    empty = PastData(pg, FakeEmbedder()).lookup(s.PastDataQuery(account_id="crm-acc-00731", participant_ids=["pt_51c0e9"],
                                                                product_area="GenAI DLP"))
    assert empty.model_dump() == {"previous_cases": [], "approved_requirements": [], "decisions": [], "open_questions": [],
                                  "known_terms": [], "participant_profiles": []}


def test_past_data_read_only_for_agents():
    """Agents read past data through its index, which has no way to write."""
    assert not {n for n in dir(PastDataIndex) if n.startswith(("add", "put", "write", "delete"))}


def test_lookup_returns_terms_open_questions_and_participant_history(pg):
    """Terms approved and questions left open in earlier cases come back; so does a participant's case on another account."""
    pd = PastData(pg, FakeEmbedder())
    who = dict(KEYS, participant_ids=["pt_51c0e9", "pt_2b81d4"])
    pd.add_term(s.PastTerm(record_id="RC-2026-0098:task-RC-2026-0098-research-0001", term="Copilot Workspace plugin",
                           meaning="A coding assistant plugin.", **who))
    pd.add_open_question(s.PastOpenQuestion(record_id="RC-2026-0098:T5-n1", question_id="T5-n1", question="Block or warn for interns?",
                                            source_part_ids=["part_old_0158"], **who))
    other = dict(KEYS, case_id="RC-2026-0077", account_id="crm-acc-00999", participant_ids=["pt_51c0e9"])
    pd.add_requirement(s.PastRequirement(record_id="RC-2026-0077:FR-01", req_id="FR-01", statement="Block pasted prompts.", **other))
    assert pd.get("RC-2026-0098:T5-n1").question == "Block or warn for interns?"
    hit = pd.lookup(s.PastDataQuery(account_id="crm-acc-00731", participant_ids=["pt_51c0e9", "pt_2b81d4"], product_area="GenAI DLP"))
    assert hit.known_terms == ["Copilot Workspace plugin"]
    assert [(q["record_id"], q["question_id"], q["question"]) for q in hit.open_questions] == [
        ("RC-2026-0098:T5-n1", "T5-n1", "Block or warn for interns?")]
    assert set(hit.previous_cases) == {"RC-2026-0098", "RC-2026-0077"}  # the CISO's case on another account too
    assert [r.record_id for r in hit.approved_requirements] == ["RC-2026-0077:FR-01"]
    assert hit.participant_profiles == [{"participant_id": "pt_51c0e9", "past_cases": 2}, {"participant_id": "pt_2b81d4", "past_cases": 1}]
    alone = pd.lookup(s.PastDataQuery(account_id=None, participant_ids=["pt_51c0e9"], product_area="GenAI DLP"))
    assert set(alone.previous_cases) == {"RC-2026-0098", "RC-2026-0077"}  # no account: the participants alone still find history
