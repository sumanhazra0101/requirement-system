"""context.update: approved records to case memory and past data, then indexed (plan Task 7.8, GAP-008)."""
from datetime import date

import pytest

from reqagent.config.loader import load_config, load_policies
from reqagent.context import layer as ctx
from reqagent.context import schemas as s
from reqagent.context import warm_up
from reqagent.core import messages as m
from reqagent.core.schema_registry import spec_examples
from reqagent.stores.indexes import PastDataIndex
from tests.context import fixtures as fx
from tests.context.fakes import FakeEmbedder, MemoryObjects, ScriptedGateway

ROOT = fx.__file__.rsplit("/tests/", 1)[0]
CONFIG, POLICIES = load_config(ROOT + "/config"), load_policies(ROOT + "/policies")
UPDATE = m.ContextUpdate.model_validate(next(e.data for e in spec_examples(["architecture-overview.md"])
                                             if e.data.get("command") == "context.update"))


@pytest.fixture
def approved(pg):
    layer = ctx.ContextLayer(pool=pg, objects=MemoryObjects(fx.package_objects() | fx.review_objects()), config=CONFIG,
                             policies=POLICIES, gateway=ScriptedGateway(fx.full_script()), embedder=FakeEmbedder())
    layer.run(fx.context_run())
    return layer, layer.update(UPDATE)


@pytest.mark.spec("GAP-008")
def test_approved_records_in_past_data(approved, pg):
    layer, reply = approved
    assert isinstance(reply, m.ContextUpdated) and (reply.run_id, reply.review_id, reply.updated) == (
        "run-RC-2026-0142-03", "rev-RC-2026-0142-r3", ["case_context", "past_data"])
    hit = layer.past.lookup(s.PastDataQuery(account_id="crm-acc-00731", product_area="GenAI DLP"))
    assert hit.previous_cases == [fx.CASE] and {r.req_id for r in hit.approved_requirements} == {"FR-02", "FR-04"}
    assert {d.feedback_id for d in hit.decisions} == {"fb-r1-02", "fb-r1-03", "fb-r2-01"}
    answer = layer.past.get("RC-2026-0142:T11-n1")
    assert (answer.question, answer.answer) == ("Do we block or only warn for contractors?", fx.FB_R1[0]["comment"])
    with pg.connection() as conn:
        assert conn.execute("SELECT count(*) FROM app.case_approved").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM app.case_results").fetchone()[0] == 6


def test_index_finds_new_decision(approved, pg):
    idx = PastDataIndex(pg, FakeEmbedder())
    assert idx.keyword("logging only acceptable", {"kind": "decision"}, 3)[0]["record_id"] == "RC-2026-0142:fb-r1-02"
    assert idx.vector("internal tools must block restricted data", {"account_id": "crm-acc-00731"}, 1)[0]["record_id"] == \
        "RC-2026-0142:fb-r1-02"


def test_update_twice_writes_once(approved, pg):
    layer, _ = approved
    layer.update(UPDATE)
    with pg.connection() as conn:
        assert conn.execute("SELECT count(*) FROM app.past_records").fetchone()[0] == 6


def test_the_next_case_for_the_account_sees_past_data(approved, pg):
    layer, _ = approved
    brief, _ = warm_up.warm_up(fx.CASE, memory=layer.memory, past_data=layer.past, config=CONFIG, policies=POLICIES,
                               today=date(2026, 11, 1))
    assert brief.history.previous_cases == [fx.CASE] and brief.notes == [] and brief.seeded_topics


def test_records_read_from_the_documents_consolidation_writes():
    """The BRD's requirement has a statement and cites evidence (why -> E<n> -> part_id); the ERD's has a summary and no
    statement (consolidation-layer-spec.md K9). One past record per requirement, from the BRD, with its parts."""
    import json
    from datetime import datetime, timezone
    from types import SimpleNamespace

    from reqagent.context import update

    brd = {"doc": "brd", "requirements": [{"req_id": "FR-04", "statement": "Block Restricted-class data pasted into GenAI apps.",
                                           "type": "functional", "why": [{"n": 1, "text": "The CISO said so.", "cite": "E1"},
                                                                         {"n": 2, "text": "A decision.", "cite": None}]}],
           "evidence": {"E1": {"kind": "call", "part_id": "part_4be1c09d_e1_0042", "quote": "For us blocking is a must."}}}
    erd = {"doc": "erd", "requirements": [{"req_id": "FR-04", "summary": "Prompt inspection with block action.", "type": "functional",
                                           "why": [{"n": 1, "cite": "E1"}]}],
           "evidence": {"E1": {"kind": "call", "part_id": "part_4be1c09d_e1_0042"}}}
    objects = MemoryObjects({"case/RC-1/outputs/brd_v1.json": json.dumps(brd).encode(),
                             "case/RC-1/outputs/erd_v1.json": json.dumps(erd).encode()})
    memory = SimpleNamespace(get_case=lambda case_id: None, get_open_questions=lambda case_id: [])
    cmd = UPDATE.model_copy(update={"case_id": "RC-1", "feedback_keys": [], "approved_outputs": [
        m.Output(kind="brd", key="case/RC-1/outputs/brd_v1.json"), m.Output(kind="erd", key="case/RC-1/outputs/erd_v1.json")]})
    records = update.approved_records(cmd, objects=objects, memory=memory, now=datetime(2026, 10, 19, tzinfo=timezone.utc))
    [req] = records.requirements
    assert (req.req_id, req.statement, req.source_part_ids) == ("FR-04", brd["requirements"][0]["statement"], ["part_4be1c09d_e1_0042"])


def test_approved_terms_and_unanswered_questions_become_past_data(pg):
    """A research result that answered what a term means is an approved term; an open question no reviewer answered is
    carried to later cases. Both carry the case's participants, so later cases can find them by participant."""
    import json

    research = {"task_id": "task-RC-2026-0142-research-0001", "agent": "external_research", "definition_version": "1.0.0",
                "status": "answered", "answer": {"term": "Copilot Workspace plugin", "meaning": "A coding assistant plugin."}}
    not_found = {"task_id": "task-RC-2026-0142-research-0002", "agent": "external_research", "definition_version": "1.0.0",
                 "status": "not_found", "answer": {"term": "Blue Lantern"}}
    results = {f"case/{fx.CASE}/results/{d['task_id']}.json": json.dumps(d).encode() for d in (research, not_found)}
    no_agent = CONFIG.needs.model_copy(update={"directory": [d for d in CONFIG.needs.directory if d.need != "prior_decision"]})
    layer = ctx.ContextLayer(pool=pg, objects=MemoryObjects(fx.package_objects() | fx.review_objects() | results),
                             config=CONFIG.model_copy(update={"needs": no_agent}), policies=POLICIES,
                             gateway=ScriptedGateway(fx.full_script()), embedder=FakeEmbedder())
    layer.run(fx.context_run())  # T9-n1 (no agent) and T11-n1 become open questions; only T11-n1 is answered in review
    layer.update(UPDATE.model_copy(update={"task_results": list(results)}))
    term = layer.past.get("RC-2026-0142:task-RC-2026-0142-research-0001")
    assert (term.term, term.meaning, term.participant_ids) == ("Copilot Workspace plugin", "A coding assistant plugin.",
                                                              ["pt_51c0e9", "pt_2b81d4"])
    assert layer.past.get("RC-2026-0142:task-RC-2026-0142-research-0002") is None  # the meaning was not found: not approved
    q = layer.past.get("RC-2026-0142:T9-n1")
    assert (q.question, q.source_part_ids) == ("As we agreed last quarter, logging is fine for internal tools", ["part_4be1c09d_e1_0063"])
    assert layer.past.get("RC-2026-0142:T11-n1").answer == fx.FB_R1[0]["comment"]  # answered: an answer, not an open question
