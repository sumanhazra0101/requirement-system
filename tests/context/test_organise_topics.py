"""Organise topics, the Brain's second pass (context-layer-spec.md C5; plan Task 7.5): every code check the spec lists."""
import copy

import pytest

from reqagent.config.loader import load_config
from reqagent.context import organise_topics as org
from reqagent.context import schemas as s
from reqagent.context.extract_items import StepFailed
from reqagent.core.enums import ReasonCode
from tests.context import fixtures as fx
from tests.context.fakes import ScriptedGateway

CONFIG = load_config(fx.__file__.rsplit("/tests/", 1)[0] + "/config")
ITEMS = [s.PassOneItem.model_validate(i) for w in ("w01", "w02", "w03") for i in fx.extract_answer(w)["items"]]


def run(*answers, items=ITEMS, seeded=(), **kw):
    gw = ScriptedGateway({"organise_topics": list(answers)})
    out = org.organise(list(items), seeded=list(seeded), case_items=[], parts=fx.stored_parts(), brief=fx.brief(), config=CONFIG,
                       gateway=gw, case_id=fx.CASE, run_id="run-1", **kw)
    return out, gw


def answer(change=None):
    a = copy.deepcopy(fx.organise_answer())
    if change:
        change({t["topic_id"]: t for t in a["topics"]}, a)
    return a


def topic(out, tid):
    return next(t for t in out.topics if t.topic_id == tid)


def fixed(out):
    return {(f["topic_id"], f["check"]) for f in out.fixed}


def test_topics_match_answer_key():
    out, gw = run(answer())
    assert [t.topic_id for t in out.topics] == ["T4", "T7", "T9", "T11"] and out.fixed == [] and len(gw.calls) == 1
    assert [n.need_id for t in out.topics for n in t.needs] == ["T4-n1", "T7-n1", "T7-n2", "T9-n1", "T11-n1"]
    assert topic(out, "T7").needs[1].after == "T7-n1"
    sent = gw.calls[0]["inputs"]
    assert sent["items"][0] == {"item_id": "w01-i02", "quote": "For us blocking is a must, logging is not enough.",
                                "kind": "need", "need": None, "inputs": {}}  # quotes only, not the part text


def test_call_vs_prd_conflict_found():
    out, _ = run(answer())
    assert [c.between for c in topic(out, "T4").conflicts] == [["w08-i03", "w11-i02"]]


def test_member_quote_must_equal_item_quote():
    out, _ = run(answer(lambda t, a: t["T9"]["members"][0].update(quote="As agreed, logging is fine")))
    assert ("T9", "member_quote") in fixed(out)
    t9_item = [t for t in out.topics if any(m.item_id == "w02-i03" for m in t.members)]
    assert len(t9_item) == 1 and t9_item[0].members[0].quote == "As we agreed last quarter, logging is fine for internal tools"


def test_need_checks():
    def change(t, a):
        t["T4"]["needs"][0]["inputs"] = {"entity_id": "DLP-999"}  # not the from_item's inputs
        t["T9"]["needs"][0]["need"] = "budget_check"  # not in the catalogue
        t["T11"]["needs"][0]["from_item"] = "w03-i04"  # not a member of the topic
    def named(t, a):
        change(t, a)
        t["T11"]["reasoning_steps"][0]["refs"].append("w03-i04")  # a thought names the need's (wrong) item
    out, _ = run(answer(named))
    assert {("T4", "need_inputs"), ("T9", "need"), ("T11", "need_from_item")} <= fixed(out)
    assert topic(out, "T4").needs == [] and topic(out, "T9").needs == [] and topic(out, "T11").needs == []


def test_resolved_by_must_be_a_member_with_its_quote():
    def change(t, a):
        t["T9"].update(status="resolved_in_case", resolved_by={"item_id": "w04-i02", "quote": "Do we block or only warn for contractors?"})
        t["T7"].update(status="resolved_in_case", resolved_by={"item_id": "w03-i09", "quote": "tracked in DLP-999"})
    out, _ = run(answer(change))
    assert (topic(out, "T9").status, topic(out, "T7").status) == ("open", "open") and topic(out, "T9").resolved_by is None
    assert {("T9", "resolved_by"), ("T7", "resolved_by")} <= fixed(out)


def test_resolved_in_case_kept_when_valid():
    out, _ = run(answer(lambda t, a: t["T9"].update(status="resolved_in_case", resolved_by={
        "item_id": "w02-i03", "quote": "logging is fine for internal tools"})))
    assert topic(out, "T9").status == "resolved_in_case"


def test_conflict_must_name_members():
    def change(t, a):
        t["T4"]["conflicts"].append({"between": ["w08-i03", "w03-i04"], "note": "x"})
        t["T4"]["reasoning_steps"].append({"n": 9, "thought": "These two disagree.", "refs": ["w08-i03", "w03-i04"]})
    out, _ = run(answer(change))
    assert len(topic(out, "T4").conflicts) == 1 and ("T4", "conflict") in fixed(out)


@pytest.mark.parametrize("after", ["T99-n1", "T7-n2"])  # unknown, and a loop (T7-n2 after T7-n1 after T7-n2)
def test_after_must_exist_without_loops(after):
    out, _ = run(answer(lambda t, a: t["T7"]["needs"][0].update(after=after)))
    afters = [n.after for n in topic(out, "T7").needs]
    assert ("T7", "after") in fixed(out) and afters.count(None) >= 1 and "T99-n1" not in afters
    assert not (afters[0] == "T7-n2" and afters[1] == "T7-n1")


def test_unplaced_items_retried_then_own_topics():
    def change(t, a):
        a["topics"] = [x for x in a["topics"] if x["topic_id"] != "T11"]
    bad = answer(change)
    out, gw = run(bad, copy.deepcopy(bad), taken_topic_ids={"T11"})
    assert len(gw.calls) == 2 and "w04-i02" in " ".join(gw.calls[1]["inputs"]["errors"])
    own = topic(out, "T12")  # the next number not taken in the case
    assert [m.item_id for m in own.members] == ["w04-i02"] and [(n.need_id, n.need) for n in own.needs] == [("T12-n1", "confirmation")]
    assert ("T12", "unplaced_item") in fixed(out)


def test_item_in_two_topics_repaired():
    bad = answer(lambda t, a: t["T9"]["members"].append({"item_id": "w04-i02", "quote": "Do we block or only warn for contractors?"}))
    out, gw = run(bad, answer())
    assert len(gw.calls) == 2 and out.fixed == []


@pytest.mark.parametrize("break_it", [
    lambda t, a: t["T9"].update(reasoning_steps=[]),  # a topic with no reasoning step
    lambda t, a: t["T9"]["reasoning_steps"][0]["refs"].clear(),  # its need's item named by no step
    lambda t, a: (t["T4"]["reasoning_steps"].pop(1), t["T4"]["reasoning_steps"][0]["refs"].remove("w11-i02")),  # nor its conflict
    lambda t, a: t["T7"]["reasoning_steps"][0]["refs"].append("part_4be1c09d_e1_0042"),  # a ref that is not an item ID
])
def test_reasoning_repair_once_then_fail(break_it):
    bad = answer(break_it)
    with pytest.raises(StepFailed) as e:
        run(bad, copy.deepcopy(bad))
    assert e.value.reason == ReasonCode.invalid_reply and e.value.step == "organise_topics"


def test_scope_drops_topics_outside_it():
    """Revision rounds (§7.3): only the topics in scope may change."""
    seeded = [s.Topic.model_validate(t) for t in fx.organise_answer()["topics"]]
    new = s.PassOneItem(item_id="r3-i01", part_ids=["part_4be1c09d_e1_0048"], quote="Is that covered under DLP-482?", kind="question",
                        need="system_state", inputs={"entity_id": "DLP-482"}, confidence=0.9)

    def change(t, a):
        t["T4"]["members"].append({"item_id": "r3-i01", "quote": "Is that covered under DLP-482?"})
        t["T9"]["label"] = "Renamed"
    out, _ = run(answer(change), items=[new], seeded=seeded, scope={"T4"})
    assert [t.topic_id for t in out.topics] == ["T4"] and ("T9", "out_of_scope") in fixed(out)


def test_resolved_topic_keeps_no_open_need():
    """The case answers it, so nothing is left to find out (C5: a need is kept only if the case does not answer it)."""
    out, _ = run(answer(lambda t, a: t["T9"].update(status="resolved_in_case", resolved_by={
        "item_id": "w02-i03", "quote": "logging is fine for internal tools"})))
    assert topic(out, "T9").needs == [] and ("T9", "resolved_need") in fixed(out)
    assert [n.need_id for n in topic(out, "T4").needs] == ["T4-n1"]  # open topics keep theirs
