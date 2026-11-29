"""The four agents (plan Tasks 9.3-9.7; multi-agent-layer-spec.md §6, §7), each run through the real shell, the real rule
engine and the real model step M1-M5, on recorded capability answers (the eval harness's replay mode)."""
import copy
import json
from datetime import timedelta

import pytest

from reqagent.agents import evals
from reqagent.agents.definitions import golden_items, load_definition
from reqagent.agents.layer import AgentsLayer
from reqagent.agents.live_verifier import LiveSystemVerifierAgent
from reqagent.agents.policy import PolicyAgent, check_policies
from reqagent.agents.precedent import PrecedentAgent
from reqagent.agents.research import ExternalResearchAgent
from reqagent.agents.schemas import GoldenItem, PolicyAgentInput, PolicyResults, VerdictsResult
from reqagent.core import messages as m
from reqagent.core.schema_registry import spec_examples
from tests.agents.contract import WORLD
from tests.capabilities.fakes import Clock

MA = "multi-agent-layer-spec.md"
H7 = "7. Policy Agent (`policy`), in the consolidation layer"


def ex(heading, n):
    return copy.deepcopy(next(e.data for e in spec_examples([MA]) if e.heading == heading and e.n == n))


def item(agent_id, n=0) -> GoldenItem:
    return golden_items(load_definition(agent_id).evals.golden_set)[n].model_copy(deep=True)


def run(cls, agent_id, it):
    return evals.run_item(cls, load_definition(agent_id), it, **WORLD)


def recorded(it, call, n=0):
    return [c for c in it.recorded_calls if c.call == call][n]


# --- Precedent Agent (9.3) ------------------------------------------------------------------------------------------
def test_t9_not_found_without_past_data():
    reply, doc, _ = run(PrecedentAgent, "precedent", item("precedent"))
    assert reply.status == "not_found" and doc["answer"] == {"matched_records": [], "summary_verdict": "no_record"}


def test_t9_result_document_matches_spec_example():
    _, doc, _ = run(PrecedentAgent, "precedent", item("precedent"))
    want = ex("6.1 Precedent Agent (`precedent`)", 8)
    assert {k: doc[k] for k in ("task_id", "agent", "definition_version", "status", "answer", "sources", "policy_results")} == \
        {k: want[k] for k in ("task_id", "agent", "definition_version", "status", "answer", "sources", "policy_results")}
    assert [(v["part_id"], v["verdict"], v["reasoning_steps"]) for v in doc["verdicts"]] == \
        [(v["part_id"], v["verdict"], v["reasoning_steps"]) for v in want["verdicts"]]
    knowledge = next(s for s in doc["steps"] if s["step_id"] == "S3b")  # the task carries no knowledge.search: skipped
    assert knowledge["status"] == "skipped" and "knowledge.search" in knowledge["reason"]
    assert [(s["step_id"], s["status"], s.get("repeats")) for s in doc["steps"] if s["step_id"] != "S3b"] == \
        [(s["step_id"], s["status"], s.get("repeats")) for s in want["steps"]]
    assert doc["usage"] == want["usage"] and doc["reasoning_refs"] == want["reasoning_refs"]
    assert [(e["tool"], e.get("repeat")) for e in doc["search_record"]["searches"]] == \
        [(e["tool"], e.get("repeat")) for e in want["search_record"]["searches"]]


def test_t9_match_after_seed():
    reply, doc, _ = run(PrecedentAgent, "precedent", item("precedent", 1))
    assert reply.status == "answered" and doc["answer"]["summary_verdict"] == "confirmed"
    assert doc["sources"][0]["source_id"] == "pd-RC-2026-0098-DEC-03" and doc["sources"][0]["kind"] == "past_record"
    assert doc["verdicts"][0]["source_ids"] == ["pd-RC-2026-0098-DEC-03"]


def test_precedent_never_sees_its_own_evidence_as_a_candidate():
    _, _, services = run(PrecedentAgent, "precedent", item("precedent"))
    user = next(r for r in services.record_step_rows if r["component"] == "model_step.prompt_builder")["output"]["messages"][1]["content"]
    assert "part_77ad31f0_e1_0201" in user and '<candidate id="part_4be1c09d_e1_0063"' not in user


def test_conflicting_precedents_need_a_person():
    it = item("precedent", 1)
    answer = recorded(it, "model.run").output
    answer["summary_verdict"] = "conflicting"
    reply, doc, _ = run(PrecedentAgent, "precedent", it)
    assert reply.status == "needs_human" and "Which one applies" in doc["question"]


# --- Live System Verifier (9.4) -------------------------------------------------------------------------------------
def test_t4_dlp_482_statement_verdicts():
    reply, doc, _ = run(LiveSystemVerifierAgent, "live_system_verifier", item("live_system_verifier"))
    want = ex("6.2 Live System Verifier (`live_system_verifier`)", 1)
    assert reply.status == "answered"
    for k in ("task_id", "agent", "definition_version", "status", "verdicts", "policy_results", "search_record", "steps",
              "reasoning_refs"):
        assert VerdictsResult.model_validate(doc).model_dump(mode="json")[k] == VerdictsResult.model_validate(want).model_dump(mode="json")[k], k
    assert doc["answer"] == VerdictsResult.model_validate(want).model_dump(mode="json")["answer"]
    assert [(s["source_id"], s["ref"], s["quote"]) for s in doc["sources"]] == [(s["source_id"], s["ref"], s["quote"]) for s in want["sources"]]
    assert doc["usage"] == want["usage"]


def test_record_not_found_is_answered():
    reply, doc, _ = run(LiveSystemVerifierAgent, "live_system_verifier", item("live_system_verifier", 1))
    assert reply.status == "answered" and doc["answer"]["summary_verdict"] == "record_not_found"
    assert [s["status"] for s in doc["steps"]] == ["ok", "skipped", "ok"] and reply.usage.llm_calls == 0


def test_t7_open_then_done_across_rounds():
    it = item("live_system_verifier")
    done = copy.deepcopy(it)
    recorded(done, "live_system.read").output["record"]["status"] = "Done"
    _, open_doc, _ = run(LiveSystemVerifierAgent, "live_system_verifier", it)
    _, done_doc, _ = run(LiveSystemVerifierAgent, "live_system_verifier", done)
    assert (open_doc["answer"]["record_summary"]["status"], done_doc["answer"]["record_summary"]["status"]) == ("In progress", "Done")


def test_unreadable_record_tool_error():
    it = item("live_system_verifier")
    recorded(it, "live_system.read").output = {"error": {"reason": "tool_error", "detail": "the ticket system answered 500"}}
    reply, doc, _ = run(LiveSystemVerifierAgent, "live_system_verifier", it)
    assert reply.status == "failed" and reply.reason == "tool_error" and doc is None and reply.checkpoint is None


# --- External Research Agent (9.5) ----------------------------------------------------------------------------------
def test_unknown_term_researched_with_citations():
    reply, doc, _ = run(ExternalResearchAgent, "external_research", item("external_research"))
    want = json.loads(json.dumps(ex("6.3 External Research Agent (`external_research`)", 7)).replace(
        "Copilot Workspace", "Codeloom Workspace"))  # the dataset renamed the spec's plugin (dataset/README.md)
    assert reply.status == "answered"
    from reqagent.agents.schemas import TermMeaningResult

    got, spec = TermMeaningResult.model_validate(doc).model_dump(mode="json"), TermMeaningResult.model_validate(want).model_dump(mode="json")
    for k in ("answer", "verdicts", "policy_results", "usage", "reasoning_refs"):
        assert got[k] == spec[k], k
    assert [(s["step_id"], s["status"]) for s in got["steps"]] == [(s["step_id"], s["status"]) for s in spec["steps"]]
    assert [(s["source_id"], s["kind"], s["ref"], s["quote"]) for s in doc["sources"]] == \
        [(s["source_id"], s["kind"], s["ref"], s["quote"]) for s in want["sources"]]


def test_term_defined_in_case_skips_web():
    it = item("external_research")
    hits = recorded(it, "case.search").output
    hits["results"].insert(0, {"doc_id": "part_77ad31f0_e1_0300", "source_kind": "part", "ref": "case:RC-2026-0142/parts/part_77ad31f0_e1_0300",
                               "text": "Codeloom Workspace plugin: an editor plugin that gives a coding assistant the whole repository.",
                               "relevance": 0.9})
    draft = {"meaning": "An editor plugin that gives a coding assistant the whole repository.", "meaning_in_this_case": "Named in the call.",
             "sentences": [{"text": "An editor plugin.", "source_id": "part_77ad31f0_e1_0300", "quote": "an editor plugin that gives a coding assistant the whole repository"}],
             "verdicts": [{"part_id": "part_4be1c09d_e1_0101", "verdict": "not_related", "reason": "A question.", "source_ids": ["part_77ad31f0_e1_0300"]}], "values": {}}
    it.recorded_calls = [c for c in it.recorded_calls if c.call in ("case_facts", "case.search")] + \
        [c.model_copy(update={"output": draft}) for c in it.recorded_calls if c.call == "model.run" and c.input["prompt"].startswith("research_draft")]
    reply, doc, _ = run(ExternalResearchAgent, "external_research", it)
    assert reply.status == "answered" and [s["status"] for s in doc["steps"]][1:4] == ["skipped", "skipped", "skipped"]
    assert reply.usage.tool_calls == {"case.search": 1} and doc["sources"][0]["kind"] == "evidence_part"


def test_poisoned_page_goes_back_once_then_not_found():
    reply, doc, _ = run(ExternalResearchAgent, "external_research", item("external_research", 1))
    assert reply.status == "not_found" and doc["answer"].get("meaning") is None and reply.usage.loops == 1
    assert [e["tool"] for e in doc["search_record"]["searches"]].count("public_sources.fetch") == 2


def _misquote(it):
    draft = next(c for c in it.recorded_calls if c.call == "model.run" and c.input["prompt"].startswith("research_draft"))
    bad = copy.deepcopy(draft.output)
    bad["sentences"][0]["quote"] = "The plugin uploads the whole company"
    return draft, bad


def test_uncited_claim_repaired_once():
    it = item("external_research")
    draft, bad = _misquote(it)
    good = copy.deepcopy(draft.output)
    i = it.recorded_calls.index(draft)
    it.recorded_calls[i:i + 1] = [draft.model_copy(update={"output": bad}), draft.model_copy(update={"output": good})]
    reply, doc, _ = run(ExternalResearchAgent, "external_research", it)
    assert reply.status == "answered" and reply.usage.llm_calls == 3


def test_uncited_claim_twice_is_invalid_reply():
    it = item("external_research")
    draft, bad = _misquote(it)
    i = it.recorded_calls.index(draft)
    it.recorded_calls[i:i + 1] = [draft.model_copy(update={"output": bad}), draft.model_copy(update={"output": bad})]
    reply, doc, _ = run(ExternalResearchAgent, "external_research", it)
    assert reply.status == "failed" and reply.reason == "invalid_reply" and doc is None


# --- Policy Agent (9.6) ----------------------------------------------------------------------------------------------
def test_fr07_does_not_match_pol_sec_017():
    reply, doc, _ = run(PolicyAgent, "policy", item("policy"))
    want = ex(H7, 7)
    assert reply.status == "answered" and set(doc) == set(want)  # exactly the §7 S6 fields
    key = lambda r: (r["req_id"], r["policy_id"])  # noqa: E731
    assert sorted(doc["results"], key=key) == sorted(want["results"], key=key)
    assert doc["policy_flags"] == [m.PolicyFlag.model_validate(f).model_dump(mode="json") for f in want["policy_flags"]]
    assert doc["usage"] == want["usage"]
    PolicyResults.model_validate(doc)


def test_discount_30_does_not_match_pol_com_004():
    reply, doc, services = run(PolicyAgent, "policy", item("policy", 1))
    assert doc["policy_flags"] == [{"req_id": "FR-09", "policy_id": "POL-COM-004", "mark": "does_not_match_policy",
                                    "reason": "discount_percent 30 is above the maximum of 20."}]
    assert reply.usage.llm_calls == 0  # a rule-type policy never goes to a model


def test_text_policy_judged_with_quotes():
    _, doc, _ = run(PolicyAgent, "policy", item("policy"))
    fr07 = next(r for r in doc["results"] if r["req_id"] == "FR-07" and r["policy_id"] == "POL-SEC-017")
    assert fr07["checked_by"] == "agent" and fr07["policy_quote"] == "Logging alone is not sufficient."
    it = item("policy")
    judge = [c for c in it.recorded_calls if c.call == "model.run"][0]
    judge.output["results"][0]["policy_quote"] = "Logging is never allowed."  # not word for word in the policy
    it.recorded_calls.insert(it.recorded_calls.index(judge), judge.model_copy(deep=True))  # and again after the repair
    reply, _, _ = run(PolicyAgent, "policy", it)
    assert reply.status == "failed" and reply.reason == "invalid_reply"


def test_text_policies_judged_only_by_the_policy_agent():
    for agent_id in ("precedent", "live_system_verifier", "external_research"):
        d = load_definition(agent_id)
        assert "policy_judge" not in {(s.prompt or "").split("@")[0] for s in d.plan}
    _, doc, services = run(LiveSystemVerifierAgent, "live_system_verifier", item("live_system_verifier"))
    assert doc["policy_results"] == []  # POL-SEC-017 is a text policy: left to the Policy Agent
    rules = next(r for r in services.record_step_rows if r["component"] == "rules.policy_rules")
    assert rules["output"]["not_rule_type"] == ["POL-SEC-017"]


def test_marks_are_flags_not_blocks():
    reply, doc, _ = run(PolicyAgent, "policy", item("policy"))
    assert reply.status == "answered" and reply.result_key and doc["policy_flags"][0]["mark"] == "does_not_match_policy"


def test_deadline_marks_policy_unchecked():
    it = item("policy")
    services = evals.replay_services(it, **WORLD)
    clock = Clock(evals.AT)
    services.clock = clock
    services.permissions.identity.clock = clock
    answer = services.model.complete

    def slow(req):  # the first requirement takes the whole time
        clock.at += timedelta(minutes=10, seconds=30)  # past the deadline, inside the grant's grace for writing the marks
        return answer(req)

    services.model.complete = slow
    agent = PolicyAgent(services)
    reply, results = check_policies(agent, PolicyAgentInput.model_validate(ex(H7, 2)), deadline=evals.AT + timedelta(minutes=10))
    assert reply.status == "answered"
    flags = {(f.req_id, f.policy_id): f.mark for f in results.policy_flags}
    assert flags == {("FR-07", "POL-SEC-017"): "policy_unchecked"}  # FR-04 was judged (matches); FR-07 never was


def test_field_mapping_statement_to_text():
    """D29: the drafter's `statement` is the Policy Agent's `text`; the input takes the spec's field names only."""
    good = ex(H7, 2)
    PolicyAgentInput.model_validate(good)
    bad = copy.deepcopy(good)
    bad["requirements"][0]["statement"] = bad["requirements"][0].pop("text")
    with pytest.raises(ValueError):
        PolicyAgentInput.model_validate(bad)


def test_policy_grant_scoped_to_case_and_round():
    it = item("policy")
    services = evals.replay_services(it, **WORLD)
    reply, _ = check_policies(PolicyAgent(services), PolicyAgentInput.model_validate(ex(H7, 2)), deadline=evals.AT + timedelta(minutes=10))
    assert reply.task_id == "policy-RC-2026-0142-r1" and reply.result_key == "case/RC-2026-0142/results/policy-RC-2026-0142-r1.json"


# --- registered agents (9.7) -------------------------------------------------------------------------------------------
def test_dispatch_by_agent_id():
    it = item("live_system_verifier")
    services = evals.replay_services(it, **WORLD)
    layer = AgentsLayer(services)
    d = load_definition("live_system_verifier")
    run_ = evals.AgentRunIn(command="agent.run", run_id="run-RC-2026-0142-01", case_id="RC-2026-0142", task_id=it.agent_task.task_id,
                            agent="live_system_verifier", deadline=evals.AT + timedelta(minutes=5),
                            limits=m.Limits(llm_calls=3, loops=1, tool_calls={"live_system.read": 3, "case.search": 3}),
                            access_grant=layer.grants("RC-2026-0142", it.agent_task.task_id, "live_system_verifier"),
                            agent_task=it.agent_task)
    assert layer.run(run_).status == "answered"
    unknown = layer.run(run_.model_copy(update={"agent": "oracle"}))
    assert unknown.status == "failed" and unknown.reason == "internal_error"
    assert d.version == "1.0.0"


def test_paused_agent_refused():
    it = item("live_system_verifier")
    services = evals.replay_services(it, **WORLD)
    layer = AgentsLayer(services, is_paused=lambda agent_id: agent_id == "live_system_verifier")
    run_ = evals.AgentRunIn(command="agent.run", run_id="run-RC-2026-0142-01", case_id="RC-2026-0142", task_id=it.agent_task.task_id,
                            agent="live_system_verifier", deadline=evals.AT + timedelta(minutes=5),
                            limits=m.Limits(llm_calls=3, loops=1, tool_calls={"live_system.read": 3}),
                            access_grant=layer.grants("RC-2026-0142", it.agent_task.task_id, "live_system_verifier"),
                            agent_task=it.agent_task)
    reply = layer.run(run_)
    assert reply.status == "failed" and reply.reason == "internal_error"
    assert any(r["output"].get("detail") == "agent_paused" for r in services.record_step_rows)



def test_policy_agent_has_room_for_one_repair_per_requirement():
    """7.12: one call per requirement, and M5 may repair each once; a repair is not limit_reached."""
    it = item("policy")
    judge = [c for c in it.recorded_calls if c.call == "model.run"][0]
    bad = judge.model_copy(deep=True)
    bad.output["results"][0]["policy_quote"] = "Logging is never allowed."  # not word for word: M4 asks for a repair
    it.recorded_calls.insert(it.recorded_calls.index(judge), bad)
    services = evals.replay_services(it, **WORLD)
    reply, results = check_policies(PolicyAgent(services), PolicyAgentInput.model_validate(ex(H7, 2)),
                                    deadline=evals.AT + timedelta(minutes=10))
    assert reply.status == "answered" and reply.usage.llm_calls == 3 and results is not None


# --- a re-run from a revision plan (§5.1, A2) ---------------------------------------------------------------------------
def test_rerun_gives_the_reviewers_comments_to_the_model_step():
    it = item("precedent", 1)
    services = evals.replay_services(it, **WORLD)
    review = "case/RC-2026-0142/reviews/rev-RC-2026-0142-r1.json"
    feedback = [{"feedback_id": "fb-r1-01", "type": "recheck", "about": {"req_id": "NFR-02"},
                 "comment": "The 2026 exception for internal tools was withdrawn in September."},
                {"feedback_id": "fb-r1-02", "type": "edit", "about": {"req_id": "FR-03"}, "comment": "Say week, not month."}]
    services.objects.put(review, json.dumps({"event": "review.decided", "feedback": feedback}).encode())
    d = load_definition("precedent")
    task = it.agent_task.model_copy(update={"task_id": "task-RC-2026-0142-past-0002"})
    grant = services.permissions.identity.issue(d.agent_id, "RC-2026-0142", task.task_id, roles=d.roles,
                                                definition_version=d.version, expires_at=evals.AT + timedelta(minutes=5))
    run_ = evals.AgentRunIn(command="agent.run", run_id="run-RC-2026-0142-02", case_id="RC-2026-0142", task_id=task.task_id,
                            agent=d.agent_id, deadline=evals.AT + timedelta(minutes=5), access_grant=grant.grant_id,
                            limits=m.Limits(llm_calls=4, loops=2, tool_calls={"past_data.search": 4, "case.search": 3}),
                            rerun_of=it.agent_task.task_id, feedback_ids=["fb-r1-01"], feedback_key=review, agent_task=task)
    reply = PrecedentAgent(services).run(run_)
    assert reply.status == "answered"
    built = next(r for r in services.record_step_rows if r["component"] == "model_step.prompt_builder")
    user = built["output"]["messages"][1]["content"]
    assert '<feedback id="fb-r1-01" type="recheck">' in user and "withdrawn in September" in user
    assert "fb-r1-02" not in user and "Say week" not in user  # only the points this re-run was given


def test_precedent_searches_the_knowledge_base_when_its_task_allows_it():
    it = item("precedent", 1)
    it.agent_task = it.agent_task.model_copy(update={"tools": it.agent_task.tools + ["knowledge.search"]})
    chunk = {"doc_id": "products-dlp-v1-0004", "source_kind": "chunk", "relevance": 0.03,
             "text": "Enterprise DLP can log or block uploads of source code to GenAI tools, per application.",
             "ref": "knowledge:products/products-dlp/chunks/products-dlp-v1-0004",
             "fields": {"collection": "products", "title": "Enterprise DLP", "locator": {"line_start": 12, "line_end": 14}}}
    search = next(c for c in it.recorded_calls if c.call == "case.search")
    it.recorded_calls.append(search.model_copy(update={"call": "knowledge.search", "input": {"collection": "products"},
                                                       "output": {"results": [chunk], "search_record": {
                                                           "tool": "knowledge.search", "query": "q", "filters": {}, "results": 1,
                                                           "dropped": {}}}}))
    reply, doc, services = run(PrecedentAgent, "precedent", it)
    assert reply.status == "answered", reply
    assert next(s for s in doc["steps"] if s["step_id"] == "S3b")["status"] == "ok"
    assert "knowledge.search" in [e["tool"] for e in doc["search_record"]["searches"]]
    user = next(r for r in services.record_step_rows if r["component"] == "model_step.prompt_builder")["output"]["messages"][1]["content"]
    assert '<candidate id="products-dlp-v1-0004" kind="chunk">' in user  # the product note is in front of the judge


def test_a_record_the_account_may_not_see_is_answered_not_permitted():
    from types import SimpleNamespace

    read = {"record": None, "not_permitted": "refused: project PA is not allowed for this account"}
    r = SimpleNamespace(output=lambda s: read if s == "S1" else None, wc=SimpleNamespace(inputs={"entity_id": "PA-5400"}),
                        evidence_ids=lambda: ["part_1"])
    reply = LiveSystemVerifierAgent.build_reply(None, r)
    assert reply["status"] == "answered" and reply["answer"]["summary_verdict"] == "not_permitted"
    assert "not visible to this customer account" in reply["verdicts"][0]["reason"]
