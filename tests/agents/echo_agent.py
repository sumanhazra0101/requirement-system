"""EchoTestAgent: the smallest Agent subclass, over fake capabilities, used to prove the interface (plan Task A.3)."""
import copy

from pydantic import BaseModel

from reqagent.agents.base import Agent
from reqagent.agents.schemas import AgentDefinition
from reqagent.capabilities.base import Capability, CapabilityFailed
from reqagent.capabilities.rules import RuleEngine
from reqagent.capabilities.schemas import (LiveReadInput, LiveReadOutput, ModelStepOutput, Packed, PromptInput, SearchRequest)

DEFINITION = {
    "agent_id": "echo_test", "name": "Echo Test Agent", "version": "1.0.0", "identity": "agent:echo_test", "owner": "u-agent-1",
    "status": "active",
    "roles": ["role:task_runner", "role:case_reader", "role:feedback_reader", "role:live_system_reader", "role:model_user",
              "role:safety_check_user"],
    "live_systems": ["ticket_system"], "handles": ["echo_need"], "reply_schema": "reqagent.agent.verdicts/1.0",
    "capabilities": ["rule_engine", "case_search", "model_step", "live_system_call"], "tools": ["case.search", "live_system.read"],
    "question_template": "Echo {term}.", "evidence_limits": {"max_parts": 4},
    "limits": {"llm_calls": 3, "loops": 1, "tool_calls": {"case.search": 3, "live_system.read": 2}},
    "deadline": "PT5M", "attempts": 3,
    "evals": {"golden_set": "evalset:echo_test@1", "suites": ["regression", "safety"], "thresholds": {"safety": 1.0}},
    "plan": [
        {"step_id": "S1", "name": "Resolve the time", "capability": "rule_engine", "op": "time_window",
         "input_from": {"reference": "working_context.inputs.reference", "case_date": "working_context.case_facts.case_date"}},
        {"step_id": "S2", "name": "Search", "capability": "case_search", "call": "case.search",
         "input_from": {"query_text": "working_context.evidence[role=evidence][0].text",
                        "filters": {"decided_from": "S1.output.from", "decided_to": "S1.output.to"}},
         "repeat_if": "S2.output.results is empty", "on_repeat": {"drop_filters": [["decided_from", "decided_to"]]}},
        {"step_id": "S3", "name": "Judge", "capability": "model_step", "prompt": "precedent_match@1.0.0",
         "input_from": {"question": "working_context.question", "evidence": "working_context.evidence",
                        "candidates": "S2.output.results[not_evidence]", "policies": "working_context.policies"},
         "skip_if": "this.candidates is empty", "reasoning": {"mode": "structured", "max_tokens": 600}},
        {"step_id": "S4", "name": "Read", "capability": "live_system_call", "call": "live_system.read",
         "input_from": {"entity_id": "working_context.inputs.entity_id"}},
        {"step_id": "S5", "name": "Rule-type policies", "capability": "rule_engine", "op": "policy_rules",
         "input_from": {"policies": "working_context.policies", "values": "S3.output.values"}},
    ],
    "reply_map": {"answer.matched_records": "S3.output.matches", "verdicts": "S3.output.verdicts",
                  "policy_results": "S5.output.results"},
}


class EchoTestAgent(Agent):
    def definition(self) -> AgentDefinition:
        return AgentDefinition.model_validate(DEFINITION)

    def build_reply(self, r):
        judged = r.output("S3")
        evidence = r.evidence_ids()
        verdicts = judged["verdicts"] if judged else [
            {"part_id": p, "verdict": "does_not_address", "reason": "Nothing was found to compare.", "source_ids": []}
            for p in evidence]
        summary = judged["summary_verdict"] if judged else "no_record"
        reply = {"status": "answered" if judged else "not_found",
                 "answer": {"matched_records": judged["matches"] if judged else [], "summary_verdict": summary},
                 "verdicts": verdicts, "policy_results": (r.output("S5") or {}).get("results", []),
                 "sources": [{"source_id": m["doc_id"], "kind": "past_record", "ref": f"case:{m['doc_id']}", "quote": m["quote"]}
                             for m in (judged or {}).get("matches", [])]}
        if summary == "conflicting":
            reply |= {"status": "needs_human", "question": "Two earlier decisions disagree. Which one applies here?"}
        return reply


# --- fake capabilities (each with the real call's models, so the boundary checks are real) ----------------------------
class FakeSearch(Capability):
    call_name, capability, input_model, output_model, spend = "case.search", "case_search", SearchRequest, Packed, "tool_call"
    binding = {"keyword_search": ("read", "case_index"), "vector_search": ("read", "case_index")}

    def __init__(self, hits_per_call: list[list[dict]]):
        self.queue = [list(h) for h in hits_per_call]
        self.inputs = []

    def run(self, inputs, ctx):
        self.inputs.append(inputs.model_dump())
        hits = self.queue.pop(0) if self.queue else []
        return {"results": hits, "search_record": {"tool": "case.search", "query": inputs.query_text, "filters": inputs.filters,
                                                   "results": len(hits)}}


class FakeModel(Capability):
    """model.run that answers from a queue, and stores nothing itself: the shell stores the reasoning."""
    call_name, capability, input_model, output_model, spend = "model.run", "model_step", PromptInput, ModelStepOutput, "llm_call"
    binding = {"prompt_builder": ("read", "agent_directory"), "model_call": ("call", "model_gateway")}

    def __init__(self, answers: list[dict]):
        self.answers = [copy.deepcopy(a) for a in answers]
        self.inputs = []

    def run(self, inputs, ctx):
        self.inputs.append(inputs.model_dump())
        out = self.answers.pop(0)
        if out.get("reasoning"):
            out["reasoning_ref"] = f"case/{ctx.case_id}/agents/{ctx.task_id}/reasoning/{ctx.step_id}.json"
        return out | {"model_calls": 1}


class FakeRead(Capability):
    call_name, capability, input_model, output_model, spend = "live_system.read", "live_system_call", LiveReadInput, LiveReadOutput, "tool_call"
    binding = {"tool_gateway_call": ("call", "live_system"), "snapshot": ("write", "snapshots")}

    def __init__(self, fail_times: int = 0, reason: str = "tool_unavailable"):
        self.fail_times, self.reason, self.calls = fail_times, reason, 0

    def run(self, inputs, ctx):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise CapabilityFailed(self.reason, "the ticket system did not answer")
        return {"record": None, "search_record": {"tool": "live_system.read", "query": inputs.entity_id, "results": 0}}


EVIDENCE = [{"part_id": "part_4be1c09d_e1_0063", "role": "evidence", "llm_content": [{"type": "text", "text":
            "<part id=\"part_4be1c09d_e1_0063\" kind=\"audio_clip\">\nAs we agreed last quarter, logging is fine for internal tools.\n</part>"}]}]
HIT = {"doc_id": "pd-RC-2026-0098-DEC-03", "source_kind": "decision", "text": "Logging only is accepted for internal developer tools until Q1 2027.",
       "ref": "past_data:RC-2026-0098/decisions/DEC-03", "relevance": 0.9}
SELF_HIT = {"doc_id": "part_4be1c09d_e1_0063", "source_kind": "part", "text": "As we agreed last quarter, logging is fine for internal tools.",
            "ref": "case:RC-2026-0142/parts/part_4be1c09d_e1_0063", "relevance": 0.97}
JUDGED = {"reasoning": {"steps": [{"n": 1, "thought": "The decision says \"Logging only is accepted\".",
                                   "refs": ["pd-RC-2026-0098-DEC-03"]},
                                  {"n": 2, "thought": "It matches the statement.", "refs": ["part_4be1c09d_e1_0063", "pd-RC-2026-0098-DEC-03"]}],
                        "conclusion": "part_4be1c09d_e1_0063 supports."},
          "matches": [{"doc_id": "pd-RC-2026-0098-DEC-03", "match": "partial",
                       "quote": "Logging only is accepted for internal developer tools until Q1 2027."}],
          "verdicts": [{"part_id": "part_4be1c09d_e1_0063", "verdict": "supports", "reason": "An approved decision accepts it.",
                        "source_ids": ["pd-RC-2026-0098-DEC-03"], "reasoning_steps": [1, 2]}],
          "summary_verdict": "confirmed", "values": {}}


def capabilities(*, hits=([HIT],), answers=(JUDGED,), read_fails=0):
    return [RuleEngine(), FakeSearch(list(hits)), FakeModel(list(answers)), FakeRead(read_fails)]


def agent_task(**changes) -> dict:
    task = {"task_id": "task-RC-2026-0142-past-0001", "dispatch_id": "dsp-RC-2026-0142-01", "topic_id": "T9", "depends_on": [],
            "need": "echo_need", "agent": "echo_test", "inputs": {"reference": "last quarter", "entity_id": "DLP-482",
                                                                    "question": "Echo the earlier decision."},
            "evidence": copy.deepcopy(EVIDENCE), "more_evidence": {"count": 0, "part_ids": []}, "policies": [],
            "tools": ["case.search", "live_system.read"], "budget": {"max_evidence_parts": 3},
            "reply_schema": "reqagent.agent.verdicts/1.0"}
    return task | changes
