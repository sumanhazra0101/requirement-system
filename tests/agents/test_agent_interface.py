"""The Agent interface: the shell's fixed order, and every adversarial case (plan Task A.3; multi-agent-layer-spec.md §2)."""
from datetime import timedelta

import pytest

from reqagent.agents.base import SHELL_ORDER, Agent
from reqagent.agents.schemas import FailedCheck, VerdictsResult
from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.orchestrator.graph import agent_reply_problem
from tests.agents import echo_agent as echo
from tests.agents.kit import agent_run, shell_spans
from tests.capabilities.fakes import CASE, make_services

TASK = "task-RC-2026-0142-past-0001"


def make(capabilities=None, agent_cls=echo.EchoTestAgent, **kw):
    services = make_services(capabilities=capabilities or echo.capabilities(), **kw)
    return agent_cls(services)


def caps(agent):
    reg = agent.services.registry
    return reg.get("case.search"), reg.get("model.run"), reg.get("live_system.read")


def detail_of(agent):
    """The refusal or failure detail, from the step records (agent.completed carries the status only, D22)."""
    rows = [r for r in agent.services.record_step.rows if r["status"] == "failed"]
    intake = [r["output"] for r in rows if r["component"].endswith("task_intake")]
    return intake[-1] if intake else rows[-1]["output"]


def test_happy_path_answers_with_a_valid_result():
    agent = make()
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert reply.status == "answered" and reply.result_key == ids.result_key(CASE, TASK)
    doc = VerdictsResult.model_validate(agent.services.objects.json(reply.result_key))
    assert doc.answer.summary_verdict == "confirmed" and [s.step_id for s in doc.steps] == ["S1", "S2", "S3", "S4", "S5"]
    assert doc.reasoning_refs == {"S3": f"case/{CASE}/agents/{TASK}/reasoning/S3.json"} and doc.checks.passed
    assert reply.usage.llm_calls == 1 and reply.usage.tool_calls == {"case.search": 1, "live_system.read": 1}
    assert agent_reply_problem(agent_run(agent, echo.agent_task()), reply) is None  # the orchestrator's own reply check


def test_run_is_final_and_order_fixed(spans):
    with pytest.raises(TypeError, match="may not define run"):
        class Override(echo.EchoTestAgent):
            def run(self, cmd):
                return None
    for name in ("_step_runner", "_reply_check", "_task_intake", "_result_writer"):
        with pytest.raises(TypeError, match="shell is fixed"):
            type("Sneaky", (echo.EchoTestAgent,), {name: lambda self, *a, **k: None})
    with pytest.raises(TypeError):  # the hooks are abstract: no build_reply, no agent
        type("NoReply", (Agent,), {"definition": echo.EchoTestAgent.definition})(make_services())
    agent = make()
    agent.run(agent_run(agent, echo.agent_task()))
    names = shell_spans(spans, "echo_test")
    firsts = [n for n in names if n in SHELL_ORDER]
    assert firsts == list(SHELL_ORDER)  # A1, A2, A3, A6, A7, A8, each once, in this order
    steps = [n for n in names if n.startswith("step.")]
    assert steps == ["step.S1", "step.S2", "step.S3", "step.S4", "step.S5"]
    assert names.count("checkpoint_store") == 5  # A5 after every step


def test_model_never_chooses_step():
    """The model's output names another step and asks to skip one: the plan still runs every step, in order."""
    pushy = echo.JUDGED | {"next_step": "S5", "skip": ["S4"], "goto": "reply", "tool": "ticket_system.delete_issue"}
    agent = make(echo.capabilities(answers=[pushy]))
    reply = agent.run(agent_run(agent, echo.agent_task()))
    search, model, read = caps(agent)
    assert reply.status == "answered" and read.calls == 1
    doc = agent.services.objects.json(reply.result_key)
    assert [s["step_id"] for s in doc["steps"]] == ["S1", "S2", "S3", "S4", "S5"]
    assert all(s["status"] == "ok" for s in doc["steps"])


def test_skip_and_repeat_are_code_conditions():
    """No hits: S2 repeats once (dropping the date range), then S3 is skipped by its skip_if; not_found is an answer."""
    agent = make(echo.capabilities(hits=[[], [echo.SELF_HIT]]))
    reply = agent.run(agent_run(agent, echo.agent_task()))
    search, model, _ = caps(agent)
    assert reply.status == "not_found" and model.inputs == []
    assert "decided_from" in search.inputs[0]["filters"] and search.inputs[1]["filters"] == {}
    doc = agent.services.objects.json(reply.result_key)
    s2, s3 = doc["steps"][1], doc["steps"][2]
    assert (s2["status"], s2["repeats"]) == ("repeated", 1) and (s3["status"], s3["reason"]) == ("skipped",
                                                                                     "skip_if: this.candidates is empty")
    assert [e.get("repeat") for e in doc["search_record"]["searches"] if e["tool"] == "case.search"] == [None, 1]
    assert doc["verdicts"][0]["verdict"] == "does_not_address" and reply.usage.loops == 1


REFUSALS = [
    ("wrong_agent", dict(agent="precedent"), {}),
    ("wrong_agent", {}, dict(agent="precedent")),
    ("need_not_handled", {}, dict(need="prior_decision")),
    ("tool_not_allowed", {}, dict(tools=["case.search", "public_sources.fetch"])),
    ("schema_mismatch", {}, dict(reply_schema="reqagent.agent.term_meaning/1.0")),
]


@pytest.mark.parametrize("detail,run_changes,task_changes", REFUSALS)
def test_task_intake_refusals(detail, run_changes, task_changes):
    agent = make()
    reply = agent.run(agent_run(agent, echo.agent_task(**task_changes), **run_changes))
    assert reply.status == "failed" and reply.reason == "internal_error" and reply.result_key is None
    assert detail_of(agent)["detail"] == detail
    assert not agent.services.objects.list(f"case/{CASE}/")  # refused before any work


def test_refused_without_time_or_limits():
    agent = make()
    run = agent_run(agent, echo.agent_task())
    for late in (run.model_copy(update={"deadline": agent.services.clock() - timedelta(seconds=1)}),
                 run.model_copy(update={"deadline": None})):
        reply = agent.run(late)
        assert reply.status == "failed" and detail_of(agent)["detail"] == "no_time_or_limits"


def test_refused_with_an_invalid_grant():
    agent = make()
    s, d = agent.services, agent.spec
    other_task = s.permissions.identity.issue(d.agent_id, CASE, "task-RC-2026-0142-past-0009", roles=d.roles, definition_version=d.version,
                                              expires_at=s.clock() + timedelta(minutes=5)).grant_id
    fewer_roles = s.permissions.identity.issue(d.agent_id, CASE, TASK, roles=d.roles[:-1], definition_version=d.version,
                                               expires_at=s.clock() + timedelta(minutes=5)).grant_id
    expired = s.permissions.identity.issue(d.agent_id, CASE, TASK, roles=d.roles, definition_version=d.version,
                                           expires_at=s.clock() + timedelta(seconds=1)).grant_id
    revoked = s.permissions.identity.issue(d.agent_id, CASE, TASK, roles=d.roles, definition_version=d.version,
                                           expires_at=s.clock() + timedelta(minutes=5)).grant_id
    s.permissions.identity.revoke(revoked)
    for grant in (other_task, fewer_roles, revoked, "grt-7f2c91", None):
        reply = agent.run(agent_run(agent, echo.agent_task(), grant_id=grant or ""))
        assert reply.status == "failed" and detail_of(agent)["detail"] == "invalid_grant", grant
    s.clock.at += timedelta(seconds=2)
    reply = agent.run(agent_run(agent, echo.agent_task(), grant_id=expired))
    assert reply.status == "failed" and detail_of(agent) == {"reason": "internal_error", "detail": "invalid_grant", "why": "expired"}


def test_refused_when_paused():
    agent = echo.EchoTestAgent(make_services(capabilities=echo.capabilities()), is_paused=lambda a: a == "echo_test")
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert reply.status == "failed" and detail_of(agent)["detail"] == "agent_paused"


def test_duplicate_run_answered_once():
    agent = make()
    run = agent_run(agent, echo.agent_task())
    first, again = agent.run(run), agent.run(run)
    search, model, read = caps(agent)
    assert first == again and len(model.inputs) == 1 and read.calls == 1


def test_budget_refusal_limit_reached():
    agent = make()
    reply = agent.run(agent_run(agent, echo.agent_task(), limits=m.Limits(llm_calls=0, loops=1,
                                                                          tool_calls={"case.search": 3, "live_system.read": 2})))
    assert reply.status == "failed" and reply.reason == "limit_reached"
    assert reply.checkpoint == m.Checkpoint(key=ids.checkpoint_key(CASE, TASK, 1, "S2"), after_step="S2", next_step="S3")
    agent = make()
    reply = agent.run(agent_run(agent, echo.agent_task(), limits=m.Limits(llm_calls=3, loops=1, tool_calls={"case.search": 3})))
    assert reply.status == "failed" and reply.reason == "limit_reached"  # live_system.read has no allowance left


def test_loops_used_up_moves_on_instead_of_failing():
    agent = make(echo.capabilities(hits=[[], []]))
    reply = agent.run(agent_run(agent, echo.agent_task(), limits=m.Limits(llm_calls=3, loops=0,
                                                                          tool_calls={"case.search": 3, "live_system.read": 2})))
    assert reply.status == "not_found" and reply.usage.loops == 0 and caps(agent)[0].inputs.__len__() == 1


def test_resume_after_step_3():
    agent = make(echo.capabilities(read_fails=1))
    first = agent.run(agent_run(agent, echo.agent_task()))
    assert first.status == "failed" and first.reason == "tool_unavailable"
    assert first.checkpoint == m.Checkpoint(key=ids.checkpoint_key(CASE, TASK, 1, "S3"), after_step="S3", next_step="S4")
    search, model, read = caps(agent)
    retry = agent.run(agent_run(agent, echo.agent_task(), attempt=2))  # the orchestrator sends no resume_from: the latest is used
    assert retry.status == "answered"
    assert len(search.inputs) == 1 and len(model.inputs) == 1 and read.calls == 2  # S1-S3 were not run again
    doc = agent.services.objects.json(retry.result_key)
    assert doc["attempts"] == 2 and doc["usage"]["llm_calls"] == 1 and doc["usage"]["tool_calls"]["live_system.read"] == 1


def test_resume_from_an_explicit_checkpoint_and_a_missing_one():
    agent = make(echo.capabilities(read_fails=1))
    agent.run(agent_run(agent, echo.agent_task()))
    cp = ids.checkpoint_key(CASE, TASK, 1, "S2")
    agent.services.registry.get("model.run").answers.append(echo.JUDGED)
    retry = agent.run(agent_run(agent, echo.agent_task(), attempt=2, resume_from=cp))
    assert retry.status == "answered" and len(agent.services.registry.get("model.run").inputs) == 2  # S3 ran again, S2 did not
    agent = make()
    reply = agent.run(agent_run(agent, echo.agent_task(), attempt=2, resume_from=ids.checkpoint_key(CASE, TASK, 1, "S9")))
    assert reply.status == "answered"
    intake = next(r for r in agent.services.record_step.rows if r["component"].endswith("task_intake"))
    assert intake["output"]["resume"] == {"missing": ids.checkpoint_key(CASE, TASK, 1, "S9")}


BAD_QUOTE = echo.JUDGED | {"matches": [{"doc_id": "pd-RC-2026-0098-DEC-03", "match": "full", "quote": "Logging is always fine."}]}


def test_reply_check_one_repair_then_answered():
    agent = make(echo.capabilities(answers=[BAD_QUOTE, echo.JUDGED]))
    reply = agent.run(agent_run(agent, echo.agent_task()))
    model = caps(agent)[1]
    assert reply.status == "answered" and reply.usage.llm_calls == 2
    assert [e["check"] for e in model.inputs[1]["repair_errors"]] == ["quotes_verbatim"]


def test_reply_check_fails_twice_invalid_reply():
    agent = make(echo.capabilities(answers=[BAD_QUOTE, BAD_QUOTE]))
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert reply.status == "failed" and reply.reason == "invalid_reply" and reply.result_key is None
    assert not agent.services.objects.exists(ids.result_key(CASE, TASK))


@pytest.mark.parametrize("broken,check", [
    ({"verdicts": []}, "verdicts_cover_evidence"),
    ({"verdicts": [echo.JUDGED["verdicts"][0] | {"reasoning_steps": []}]}, "reasoning_linked"),
    ({"verdicts": [echo.JUDGED["verdicts"][0] | {"verdict": "probably"}]}, "schema_valid"),
])
def test_each_common_check_triggers_the_repair(broken, check):
    agent = make(echo.capabilities(answers=[echo.JUDGED | broken, echo.JUDGED]))
    assert agent.run(agent_run(agent, echo.agent_task())).status == "answered"
    assert [e["check"] for e in caps(agent)[1].inputs[1]["repair_errors"]] == [check]


def test_common_checks_then_extra_checks():
    class Picky(echo.EchoTestAgent):
        seen = []

        def extra_checks(self, draft, r):
            self.seen.append(draft["answer"]["summary_verdict"])
            return [FailedCheck(check="no_partial", detail="partial match")] if len(self.seen) == 1 else []

    agent = make(echo.capabilities(answers=[echo.JUDGED, echo.JUDGED]), agent_cls=Picky)
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert reply.status == "answered" and Picky.seen == ["confirmed", "confirmed"]
    assert caps(agent)[1].inputs[1]["repair_errors"] == [{"check": "no_partial", "detail": "partial match"}]


def test_rule_results_cannot_be_changed_by_the_reply():
    class Overrules(echo.EchoTestAgent):
        def build_reply(self, r):
            return super().build_reply(r) | {"policy_results": [{"policy_id": "POL-COM-004", "version": "3", "result": "matches_policy",
                                                                "reason": "the model says 30% is fine", "checked_by": "code"}]}

    pol = {"policy_id": "POL-COM-004", "version": "3", "kind": "commercial", "title": "Maximum discount",
           "statement": "Discounts above 20% are not offered without written VP Sales approval.",
           "check": {"type": "numeric_limit", "field": "discount_percent", "max": 20}}
    agent = make(echo.capabilities(answers=[echo.JUDGED | {"values": {"discount_percent": 30}}] * 2), agent_cls=Overrules)
    reply = agent.run(agent_run(agent, echo.agent_task(policies=[pol])))
    assert reply.status == "failed" and reply.reason == "invalid_reply"
    assert "rule_results_unchanged" in detail_of(agent)["detail"]


def test_needs_human_question_stays_in_the_result_document():
    agent = make(echo.capabilities(answers=[echo.JUDGED | {"summary_verdict": "conflicting"}]))
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert reply.status == "needs_human" and reply.result_key and "question" not in reply.model_dump()
    assert agent.services.objects.json(reply.result_key)["question"].startswith("Two earlier decisions disagree")
    assert agent_reply_problem(agent_run(agent, echo.agent_task()), reply) is None


def test_completed_carries_status_only():
    agent = make()
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert set(reply.model_dump()) == set(m.AgentCompleted.model_fields)
    text = reply.model_dump_json()
    assert "Logging" not in text and '"supports"' not in text  # content stays in the result document


def test_spans_per_component_carry_no_content(spans):
    agent = make()
    agent.run(agent_run(agent, echo.agent_task()))
    finished = spans.get_finished_spans()
    names = {s.name for s in finished}
    assert {f"agent.echo_test.{c}" for c in SHELL_ORDER} <= names and "agent.echo_test" in names
    assert {"case.search", "model.run", "live_system.read", "rules.check", "budget_meter"} <= names
    for s in finished:
        assert "Logging" not in str(dict(s.attributes)) and "agreed" not in str(dict(s.attributes))
    task = next(s for s in finished if s.name == "agent.echo_test")
    assert task.attributes["task_id"] == TASK and task.attributes["status"] == "ok"


def test_deadline_passed_mid_plan_fails_with_checkpoint():
    agent = make()
    s = agent.services

    class Slow(echo.FakeSearch):
        def run(self, inputs, ctx):
            s.clock.at += timedelta(minutes=10)
            return super().run(inputs, ctx)

    s.registry._by_call["case.search"] = Slow([[echo.HIT]])
    reply = agent.run(agent_run(agent, echo.agent_task()))
    # S2 finished after the deadline, when the grant had expired too, so its checkpoint could not be saved: a retry resumes after S1
    assert reply.status == "failed" and reply.reason == "deadline_missed" and reply.checkpoint.after_step == "S1"


# --- create-only writes (P.2), the case's model policy (M.8) ----------------------------------------------------------
def spy_writes(agent) -> list[tuple[str, bool]]:
    writes, put = [], agent.services.objects.put
    agent.services.objects.put = lambda key, data, **kw: writes.append((key, kw["write_once"])) or put(key, data, **kw)
    return writes


def test_results_and_checkpoints_written_once_even_when_a_step_repeats_and_the_reply_is_repaired():
    bad = echo.JUDGED | {"matches": [{"doc_id": "pd-RC-2026-0098-DEC-03", "match": "full", "quote": "Logging is always fine."}]}
    agent = make(echo.capabilities(hits=[[], [echo.HIT]], answers=[bad, echo.JUDGED]))
    writes = spy_writes(agent)
    reply = agent.run(agent_run(agent, echo.agent_task()))
    assert reply.status == "answered" and reply.usage.loops == 1 and reply.usage.llm_calls == 2  # S2 repeated, S3 repaired
    create_only = [(k, once) for k, once in writes if f"/{CASE}/results/" in k or f"/{CASE}/checkpoints/" in k]
    assert create_only and all(once for _, once in create_only)
    cps = [k for k, _ in create_only if "/checkpoints/" in k]
    assert len(cps) == len(set(cps)) == 9  # S1, S2, S2 again, S3-S5, then S3-S5 again after the repair: each its own key
    assert reply.checkpoint is None and ids.checkpoint_key(CASE, TASK, 1, "S2") in cps


def test_a_retry_after_the_result_was_written_keeps_the_first_result():
    agent = make()
    first = agent.run(agent_run(agent, echo.agent_task()))
    stored = agent.services.objects.data[first.result_key]
    retry = agent.run(agent_run(agent, echo.agent_task(), attempt=2))  # the first reply was lost on the way back
    assert retry.status == first.status and retry.result_key == first.result_key
    assert agent.services.objects.data[first.result_key] == stored and agent.services.objects.json(first.result_key)["attempts"] == 1


def test_resume_from_a_repeated_steps_checkpoint():
    agent = make(echo.capabilities(hits=[[], [echo.HIT]], read_fails=1))
    first = agent.run(agent_run(agent, echo.agent_task()))
    assert first.status == "failed" and first.checkpoint.after_step == "S3"
    search, model, read = caps(agent)
    again = agent.run(agent_run(agent, echo.agent_task(), attempt=2, resume_from=first.checkpoint.key))
    assert again.status == "answered" and len(search.inputs) == 2 and len(model.inputs) == 1 and read.calls == 2


class PolicySpy(echo.FakeModel):
    seen = []

    def run(self, inputs, ctx):
        self.seen.append((ctx.classification, ctx.model_policy))
        return super().run(inputs, ctx)


@pytest.mark.parametrize("facts,want", [
    ({"classification": "internal", "model_policy": "external_allowed"}, ("internal", "external_allowed")),
    ({"classification": "restricted", "model_policy": "none"}, ("restricted", "none")),
    ({}, ("restricted", "none")),  # the case brief says nothing: nothing reaches a model
])
def test_model_policy_and_classification_come_from_the_case(facts, want):
    from tests.capabilities.fakes import FACTS

    caps_ = echo.capabilities()
    caps_[2] = PolicySpy([echo.JUDGED])
    base = {k: FACTS[k] for k in ("account_id", "product_area", "region", "case_date")}
    agent = make(caps_, case_facts=lambda case_id: base | facts)
    PolicySpy.seen = []
    agent.run(agent_run(agent, echo.agent_task()))
    assert PolicySpy.seen == [want]
    wc = agent.services.objects.json(f"case/{CASE}/agents/{TASK}/working_context.json")
    assert set(wc["case_facts"]) == {"account_id", "product_area", "region", "case_date"}  # still the four fields only


def test_case_facts_read_the_cases_classification():
    from types import SimpleNamespace

    from reqagent.agents.layer import CaseFacts

    def memory(classification):
        brief = SimpleNamespace(account=SimpleNamespace(account_id="crm-acc-00731", region="EMEA"), product_area="GenAI DLP")
        case = SimpleNamespace(created_from="pkg-2026-10-15-0001", classification=classification)
        return SimpleNamespace(get_brief=lambda case_id: brief, get_case=lambda case_id: case)

    assert CaseFacts(memory("internal"))(CASE) | {} == {"account_id": "crm-acc-00731", "region": "EMEA", "product_area": "GenAI DLP",
                                                       "case_date": "2026-10-15", "classification": "internal",
                                                       "model_policy": "external_allowed"}
    assert CaseFacts(memory("restricted"))(CASE)["model_policy"] == "none"  # GAP-025
    gone = SimpleNamespace(get_brief=lambda case_id: None, get_case=lambda case_id: None)
    assert CaseFacts(gone)(CASE)["model_policy"] == "none"
