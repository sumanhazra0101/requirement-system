"""The master architecture as test data, read straight from the master document and its sequence diagram (plan Task O.1)."""
from reqagent.core.enums import ALLOWED_CASE, ALLOWED_RUN, CaseState, RunState, TaskState
from reqagent.core.messages import MESSAGE_MODELS
from tests.conformance import spec_model as sm


def test_parser_finds_32_arrows():
    arrows = sm.arrows()
    assert len(arrows) == 32
    assert arrows[0] == sm.Arrow(1, "ingestion", "orchestrator", "package.ingested")
    assert arrows[-1] == sm.Arrow(32, "case_archive", "orchestrator", "archive.written")
    assert {a.frm for a in arrows} | {a.to for a in arrows} == set(sm.PARTICIPANTS.values())


def test_every_flow_step_has_an_arrow():
    in_diagram = {a.message for a in sm.arrows()}
    steps = sm.flow_table()
    assert [s.step for s in steps][:3] == ["1", "2", "3"] and steps[-1].step == "17"
    for s in steps:
        assert set(s.messages) <= in_diagram, s


def test_every_message_has_a_model():
    assert {a.message for a in sm.arrows()} <= set(MESSAGE_MODELS)


def test_state_tables_equal_the_enums():
    tables = sm.state_tables()
    assert tables["run"] == [s.value for s in RunState]
    assert tables["case"] == [s.value for s in CaseState]
    assert set(ALLOWED_RUN) == set(RunState) and set(ALLOWED_CASE) == set(CaseState)
    assert sm.task_states() == {s.value for s in TaskState}


def test_every_rule_row_has_an_id():
    rules = sm.rules()
    assert len(rules) == 16
    assert rules[0].id == "R01" and "depends_on" in rules[0].text
    assert len({r.id for r in rules}) == len(rules)
