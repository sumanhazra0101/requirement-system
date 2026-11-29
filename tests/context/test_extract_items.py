"""Extract items, the Brain's first pass (context-layer-spec.md C4; plan Task 7.4): every code check the spec lists."""
import copy

import pytest

from reqagent.config.loader import load_config
from reqagent.context import extract_items as ex
from reqagent.context import schemas as s
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed
from tests.context import fixtures as fx
from tests.context.fakes import ScriptedGateway

CONFIG = load_config(fx.__file__.rsplit("/tests/", 1)[0] + "/config")
P = fx.P
W01 = s.Window(window_id="w01", file=fx.CALL, part_ids=[P + n for n in ("0042", "0047", "0048", "0063", "0101", "0122", "0158")])
SIGNALS = [s.Signal(part_id=P + "0048", type="entity_id", value="DLP-482", rule="jira_key")]


def run(*answers, window=W01, signals=SIGNALS, parts=None, **kw):
    gw = ScriptedGateway({window.window_id: list(answers)})
    out = ex.extract_window(window, signals=signals, parts=parts or fx.stored_parts(), brief=fx.brief(), config=CONFIG,
                            gateway=gw, case_id=fx.CASE, run_id="run-1", **kw)
    return out, gw


def answer(**changes):
    a = copy.deepcopy(fx.extract_answer("w01"))
    for item_id, fields in changes.items():
        next(i for i in a["items"] if i["item_id"] == item_id).update(fields)
    return a


def dropped(out):
    return {(d["item_id"], d["check"]) for d in out.dropped}


def test_items_found_for_dataset():
    out, gw = run(answer())
    assert [i.item_id for i in out.items] == [i["item_id"] for i in fx.CALL_ITEMS]
    assert next(i for i in out.items if i.item_id == "w01-i02").part_ids == [P + "0042"]  # the CISO's "blocking is a must"
    assert out.dropped == [] and len(gw.calls) == 1
    sent = gw.calls[0]["inputs"]
    assert sent["kinds"] == CONFIG.playbook.kinds and [n["need"] for n in sent["need_catalogue"]][0] == "system_state"
    assert sent["window"]["parts"][2]["signals"] == [{"type": "entity_id", "value": "DLP-482"}] and sent["errors"] == []
    assert gw.calls[0]["part_policies"] == ["external_allowed"] * 7


def test_non_verbatim_quote_dropped():
    out, gw = run(answer(**{"w01-i06": {"quote": "is it tracked somewhere?"}}))
    assert dropped(out) == {("w01-i06", "quote")} and len(out.items) == 6 and len(gw.calls) == 1


def test_unknown_part_id_dropped():
    out, _ = run(answer(**{"w01-i06": {"part_ids": ["part_4be1c09d_e1_9999"]}}))
    assert dropped(out) == {("w01-i06", "part_ids")}


def test_part_of_another_window_dropped():
    """A part that exists in the case but is not one of this window's own parts."""
    out, _ = run(answer(**{"w01-i06": {"part_ids": ["part_a91f03be_e1_0014"]}}))
    assert dropped(out) == {("w01-i06", "part_ids")}


def test_unknown_need_or_kind_dropped():
    out, _ = run(answer(**{"w01-i07": {"need": "budget_check"}, "w01-i06": {"kind": "rumour"}}))
    assert dropped(out) == {("w01-i07", "need"), ("w01-i06", "kind")}


def test_copied_input_not_in_part_dropped():
    out, _ = run(answer(**{"w01-i07": {"inputs": {"entity_id": "DLP-483"}}, "w03-i09": {"inputs": {"ticket": "DLP-517"}}}))
    assert dropped(out) == {("w01-i07", "inputs"), ("w03-i09", "inputs")}


def test_reasoning_only_for_need_items():
    """An item that raises a need must name a reasoning step about its own part; one repair, then it is accepted."""
    bad = answer(**{"w01-i07": {"reasoning_steps": []}})
    out, gw = run(bad, answer())
    assert len(gw.calls) == 2 and any("w01-i07" in e for e in gw.calls[1]["inputs"]["errors"])
    assert [i.reasoning_steps for i in out.items if i.need is None] == [[], []]
    assert all(i.reasoning_steps for i in out.items if i.need)


@pytest.mark.parametrize("break_it, step_gone, item", [
    (lambda a: a["reasoning"]["steps"][0].update(refs=["part_a91f03be_e1_0014"]), 1, None),  # a part not in the window
    (lambda a: a["reasoning"]["steps"][0].update(thought='The director says "DLP-999".'), 1, None),  # quoted words not in the refs
    (lambda a: next(i for i in a["items"] if i["item_id"] == "w03-i04").update(reasoning_steps=[1]), None, "w03-i04"),
])
def test_reasoning_errors_left_after_the_repair_cost_the_need_not_the_case(break_it, step_gone, item):
    """One repair; what is still wrong then is removed (the bad step; the need of an item left without a step about its
    own part), recorded in `changed`, and the window's items are kept: one bad answer never fails the whole case."""
    bad = answer()
    break_it(bad)
    out, gw = run(bad, copy.deepcopy(bad))
    stripped = {c["item_id"] for c in out.changed if c["check"] == "need_without_reasoning"}
    assert len(gw.calls) == 2 and len(out.items) == len(answer()["items"]) and stripped
    # its need is gone (a low-confidence one then asks a person to confirm, as any unsure item does)
    assert all(i.need in (None, "confirmation") and i.reasoning_steps == [] for i in out.items if i.item_id in stripped)
    assert all(i.reasoning_steps for i in out.items if i.need and i.need != "confirmation")
    assert step_gone is None or step_gone not in [t.n for t in out.reasoning.steps]
    assert item is None or item in stripped


@pytest.mark.spec("D10")
def test_coverage_failure_retry_then_fail():
    bad = answer()
    bad["part_results"] = bad["part_results"][:-1]  # the last part of the window is not covered
    with pytest.raises(ex.StepFailed) as e:
        run(bad, copy.deepcopy(bad))
    assert e.value.reason == ReasonCode.invalid_reply and "coverage" in e.value.detail and P + "0158" in e.value.detail
    assert e.value.step == "extract_items:w01"


def test_coverage_repaired_on_the_second_call():
    bad = answer()
    bad["part_results"].append(bad["part_results"][0])  # one part twice
    out, gw = run(bad, answer())
    assert len(gw.calls) == 2 and len(out.items) == 7


def test_unparseable_answer_repaired_once():
    out, gw = run(ModelCallFailed(ReasonCode.invalid_reply, "JSON did not parse"), answer())
    assert len(gw.calls) == 2 and "did not parse" in gw.calls[1]["inputs"]["errors"][0] and len(out.items) == 7


def test_other_model_failures_are_not_repaired():
    with pytest.raises(ModelCallFailed):
        run(ModelCallFailed(ReasonCode.tool_unavailable, "every provider is rate-limited"))


def test_low_confidence_item_gets_confirmation():
    """Below the configured threshold an item with no need gets `confirmation`, so uncertainty reaches a person."""
    out, _ = run(answer(**{"w01-i06": {"confidence": 0.3}}))
    assert next(i for i in out.items if i.item_id == "w01-i06").need == "confirmation"
    assert ("w01-i06", "low_confidence") in {(d["item_id"], d["check"]) for d in out.changed}


def test_feedback_without_an_item_is_returned_not_addressed():
    """Revision rounds (§7.3): a feedback part that produced no item is retried once, then returned as not addressed."""
    a = answer()
    a["items"] = [i for i in a["items"] if i["item_id"] != "w01-i06"]
    next(r for r in a["part_results"] if r["part_id"] == P + "0047")["item_ids"] = []
    out, gw = run(a, copy.deepcopy(a), must_produce=[P + "0047", P + "0048"])
    assert out.not_addressed == [P + "0047"] and len(gw.calls) == 2 and len(out.items) == 6
    assert any(P + "0047" in e for e in gw.calls[1]["inputs"]["errors"])


def test_item_id_taken_by_another_window_or_round_is_renamed():
    """w01-i02 already names an item of an earlier window or round: this window's item gets a new ID, not dropped."""
    out, _ = run(answer(), taken_item_ids={"w01-i02", "w01-i07"})
    ids = [i.item_id for i in out.items]
    assert ids == ["w01-i02-2", "w01-i06", "w01-i07-2", "w02-i03", "w03-i04", "w03-i09", "w04-i02"] and out.dropped == []
    assert {("w01-i02", "item_id_taken"), ("w01-i07", "item_id_taken")} <= {(c["item_id"], c["check"]) for c in out.changed}
