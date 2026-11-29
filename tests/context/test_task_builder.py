"""Task builder (context-layer-spec.md C6, §6.2; plan Task 7.6), compared with the spec's own dispatch and agent_task bodies."""
from datetime import datetime, timezone

import pytest

from reqagent.config.loader import load_config, load_policies
from reqagent.context import schemas as s
from reqagent.context import task_builder as tb
from reqagent.core import messages as m
from reqagent.core.schema_registry import spec_examples
from tests.context import fixtures as fx

ROOT = fx.__file__.rsplit("/tests/", 1)[0]
CONFIG, POLICIES = load_config(ROOT + "/config"), load_policies(ROOT + "/policies")
ITEMS = {i["item_id"]: s.PassOneItem.model_validate(i) for w in ("w01", "w02", "w03") for i in fx.extract_answer(w)["items"]}
TOPICS = [s.Topic.model_validate(t) for t in fx.organise_answer()["topics"]]
NOW = datetime(2026, 10, 15, 9, 16, 41, tzinfo=timezone.utc)
SPEC = [e.data for e in spec_examples(["context-layer-spec.md"]) if e.heading.startswith("6.2")]
SPEC_DISPATCH, SPEC_BODIES = SPEC[0]["body"], [SPEC[1]["body"], *SPEC[2:]]


def build(topics=TOPICS, config=CONFIG, parts=None, **kw):
    args = dict(case_id=fx.CASE, topics=topics, items=ITEMS, parts=parts or fx.stored_parts(), brief=fx.brief(), config=config,
                policies=POLICIES, taken_task_ids=set(), dispatched={}, dispatch_id="dsp-RC-2026-0142-01", first_run=True,
                now=NOW) | kw
    record, bodies, truncated = tb.build_tasks(**args)
    TRUNCATED[:] = truncated
    return record, bodies


TRUNCATED: list[str] = []


def test_tasks_match_answer_key():
    record, bodies = build()
    keys = ("task_id", "topic_id", "need_id", "topic_label", "triggered_by", "need", "inputs", "agent", "depends_on", "status")
    assert [t.model_dump(include=set(keys)) for t in record.tasks] == [{k: t[k] for k in keys} for t in SPEC_DISPATCH["tasks"]]
    assert [q.model_dump() for q in record.open_questions] == SPEC_DISPATCH["open_questions"]
    assert record.summary == SPEC_DISPATCH["summary"] and record.first_run is True
    assert record.tasks[0].why.startswith("Names something in a live system") and "w08-i03 and w11-i02" in record.tasks[0].why
    assert "T7-n1" in record.tasks[2].why


def test_agent_task_bodies_match_spec():
    """The bodies of §6.2 messages 2-5. Three differences: the budget comes from configuration (4 parts for every need),
    and more_evidence counts the parts of this small fixture, not the full case."""
    _, bodies = build()
    by_id = {b.task_id: b for b in bodies}
    for spec in SPEC_BODIES:
        got = by_id[spec["task_id"]].model_dump()
        want = m.AgentTask.model_validate(spec).model_dump()
        for field in ("dispatch_id", "topic_id", "depends_on", "need", "agent", "inputs", "evidence", "policies", "reply_schema"):
            assert got[field] == want[field], (spec["task_id"], field)
        # a third difference: precedent tasks may also search the knowledge base (plan decision D33, config/needs.yaml)
        extra = {"knowledge.search"} if want["agent"] == "precedent" else set()
        assert set(got["tools"]) == set(want["tools"]) | extra and got["budget"] == {"max_evidence_parts": 4}
    assert by_id["task-RC-2026-0142-live-0001"].more_evidence == {"count": 1, "part_ids": ["part_4be1c09d_e1_0042"]}


@pytest.mark.spec("D2")
def test_confirmation_never_a_task():
    no_agent = CONFIG.needs.model_copy(update={"directory": [d for d in CONFIG.needs.directory if d.need != "prior_decision"]})
    record, bodies = build(config=CONFIG.model_copy(update={"needs": no_agent}))
    assert all(b.need != "confirmation" for b in bodies) and all(t.need != "confirmation" for t in record.tasks)
    assert [q.question_id for q in record.open_questions] == ["T9-n1", "T11-n1"]  # a need no agent handles, too


@pytest.mark.spec("D14")
def test_every_task_has_policies_list():
    _, bodies = build()
    assert all("policies" in b.model_dump() and isinstance(b.policies, list) for b in bodies)
    assert {b.task_id: [p.policy_id for p in b.policies] for b in bodies} == {
        "task-RC-2026-0142-live-0001": ["POL-SEC-017"], "task-RC-2026-0142-research-0001": [],
        "task-RC-2026-0142-live-0002": [], "task-RC-2026-0142-past-0001": []}
    assert bodies[0].policies[0].statement == POLICIES.get("POL-SEC-017", "4").statement  # full text from the registry


@pytest.mark.spec("GAP-024")
def test_evidence_truncated_recorded():
    two = CONFIG.needs.model_copy(update={"directory": [d.model_copy(update={"evidence_limits": {"max_parts": 2}})
                                                        for d in CONFIG.needs.directory]})
    record, bodies = build(config=CONFIG.model_copy(update={"needs": two}))
    t4 = bodies[0]
    assert [e.part_id for e in t4.evidence] == ["part_a91f03be_e1_0014", "part_77ad31f0_e1_0094"]  # the top two by rank
    assert t4.more_evidence == {"count": 3, "part_ids": ["part_4be1c09d_e1_0047", "part_4be1c09d_e1_0048", "part_4be1c09d_e1_0042"]}
    assert t4.budget == {"max_evidence_parts": 2}
    assert TRUNCATED == ["task-RC-2026-0142-live-0001"]  # recorded in the task builder's step record


def test_quarantined_and_local_only_parts_are_never_evidence():
    parts = fx.stored_parts()
    parts["part_77ad31f0_e1_0094"] = parts["part_77ad31f0_e1_0094"].model_copy(update={"flags": ["injection_suspected"]})
    parts["part_4be1c09d_e1_0048"] = parts["part_4be1c09d_e1_0048"].with_policy("local_only")
    _, bodies = build(parts=parts)
    ids = {e.part_id for b in bodies for e in b.evidence} | {p for b in bodies for p in b.more_evidence["part_ids"]}
    assert not ids & {"part_77ad31f0_e1_0094", "part_4be1c09d_e1_0048"}


def test_task_ids_never_reuse_a_taken_id():
    """The orchestrator's re-run took live-0003 in round 2; the next live task is live-0004 (architecture-overview.md §4.8)."""
    taken = {"task-RC-2026-0142-live-0001", "task-RC-2026-0142-live-0002", "task-RC-2026-0142-live-0003"}
    record, _ = build(topics=TOPICS[:1], taken_task_ids=taken)
    assert [t.task_id for t in record.tasks] == ["task-RC-2026-0142-live-0004"]


def test_needs_already_dispatched_are_skipped_and_still_depended_on():
    record, bodies = build(dispatched={"T4-n1": "task-RC-2026-0142-live-0001", "T7-n1": "task-RC-2026-0142-research-0001",
                                       "T11-n1": None}, first_run=False)
    assert [t.need_id for t in record.tasks] == ["T7-n2", "T9-n1"] and record.open_questions == []
    assert record.tasks[0].depends_on == ["task-RC-2026-0142-research-0001"] and record.tasks[0].status == "waiting"


PAST = "RC-2026-0098:FR-01"


def later_case_brief():
    from datetime import datetime as dt

    req = s.PastRequirement(record_id=PAST, req_id="FR-01", statement="Log uploads from internal tools.", case_id="RC-2026-0098",
                            review_id="rev-1", approved_at=dt(2026, 7, 1, tzinfo=timezone.utc), source_part_ids=["part_old_0007"])
    return fx.brief().model_copy(update={"history": s.History(previous_cases=["RC-2026-0098"], approved_requirements=[req])})


@pytest.mark.spec("context-layer-spec.md §6.2: carried-over topics can raise tasks of their own")
def test_need_on_a_carried_over_topic_becomes_a_task():
    """A later case: the Brain puts a need on the member of a topic carried over from RC-2026-0098, whose item is a past
    data record, not an item of this case. It conflicts with an item of this case."""
    h1 = s.Topic(topic_id="H1", label="FR-01", status="carried_over", confidence=1.0,
                 members=[s.Member(item_id=PAST, quote="Log uploads from internal tools."),
                          s.Member(item_id="w01-i02", quote=ITEMS["w01-i02"].quote)],
                 needs=[s.Need(need_id="H1-n1", need="prior_decision", inputs={"reference": "FR-01"}, from_item=PAST)],
                 conflicts=[s.Conflict(between=[PAST, "w01-i02"], note="logging was enough then; now blocking is a must")])
    record, bodies = build(topics=[h1], brief=later_case_brief(), first_run=False)
    [line], [body] = record.tasks, bodies
    assert (line.task_id, line.need_id, line.agent) == ("task-RC-2026-0142-past-0001", "H1-n1", "precedent")
    assert line.triggered_by.model_dump() == {"item_id": PAST, "part_id": "part_old_0007", "quote": "Log uploads from internal tools."}
    assert [e.part_id for e in body.evidence] == ["part_4be1c09d_e1_0042"]  # the earlier case's part is not in this case


def test_latest_statement_of_a_speaker_who_changed_it_stays_in_the_evidence():
    """The CISO first says blocking is a must (0042), then asks something else (0047), then, later, changes it (0158).
    With room for two parts, the later statement is kept and the in-between one goes to more_evidence."""
    first = ITEMS["w01-i02"].model_copy(update={"need": "system_state", "inputs": {"entity_id": "DLP-482"}})
    later = s.PassOneItem(item_id="w04-i09", part_ids=[fx.P + "0158"], quote="Do we block or only warn for contractors?", kind="need",
                          need=None, inputs={}, confidence=0.9)
    items = ITEMS | {"w01-i02": first, "w04-i09": later}
    topic = s.Topic(topic_id="T1", label="Blocking", status="open", confidence=0.9,
                    members=[s.Member(item_id=i.item_id, quote=i.quote) for i in (first, ITEMS["w01-i06"], later)],
                    needs=[s.Need(need_id="T1-n1", need="system_state", inputs={"entity_id": "DLP-482"}, from_item="w01-i02")])
    two = CONFIG.needs.model_copy(update={"directory": [d.model_copy(update={"evidence_limits": {"max_parts": 2}})
                                                        for d in CONFIG.needs.directory]})
    _, [body] = build(topics=[topic], items=items, config=CONFIG.model_copy(update={"needs": two}))
    assert [e.part_id for e in body.evidence] == [fx.P + "0042", fx.P + "0158"]
    assert body.more_evidence == {"count": 1, "part_ids": [fx.P + "0047"]}
