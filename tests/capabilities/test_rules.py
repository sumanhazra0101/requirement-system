"""Rule engine (plan Task 8.3; multi-agent-layer-spec.md §4.8): one test per operation, from the spec's examples."""
import pytest

from reqagent.capabilities import rules
from reqagent.core.schema_registry import spec_examples
from tests.capabilities.fakes import make_ctx, make_services

SPEC = "multi-agent-layer-spec.md"
POL_COM_004 = {"policy_id": "POL-COM-004", "version": "3", "kind": "commercial", "title": "Maximum discount",
               "statement": "Discounts above 20% are not offered without written VP Sales approval.",
               "check": {"type": "numeric_limit", "field": "discount_percent", "max": 20}}
POL_SEC_017 = {"policy_id": "POL-SEC-017", "version": "4", "kind": "security", "title": "Restricted data and unapproved AI services",
               "statement": "Restricted data must be blocked from reaching unapproved AI services. Logging alone is not sufficient.",
               "check": {"type": "text"}}


def example(heading, n):
    return next(e.data for e in spec_examples([SPEC]) if e.heading == heading and e.n == n)


def test_policy_rules_spec_example():
    out = rules.check("policy_rules", {k: v for k, v in example("4.8 Rule engine", 1).items() if k != "op"})
    assert out == example("4.8 Rule engine", 2)


def test_discount_over_20_does_not_match_pol_com_004():
    """POL-COM-004: 30% is above 20% by code, whatever any model says."""
    out = rules.check("policy_rules", {"policies": [POL_COM_004], "values": {"discount_percent": 30}})
    assert out["results"][0]["result"] == "does_not_match_policy" and out["results"][0]["checked_by"] == "code"
    assert out["results"][0]["reason"] == "discount_percent 30 is above the maximum of 20."
    assert rules.check("policy_rules", {"policies": [POL_COM_004], "values": {"discount_percent": 20}})["results"][0]["result"] \
        == "matches_policy"
    assert rules.check("policy_rules", {"policies": [POL_COM_004], "values": {}})["results"][0]["result"] == "not_applicable"


def test_text_policy_never_judged_by_rules():
    out = rules.check("policy_rules", {"policies": [POL_SEC_017], "values": {"enforcement_mode": "log_only"}})
    assert out == {"passed": True, "results": [], "not_rule_type": ["POL-SEC-017"]}  # §6.1 S5


def test_allowed_and_forbidden_values():
    allowed = {**POL_COM_004, "policy_id": "P-A", "check": {"type": "allowed_values", "field": "region", "values": ["EU", "US"]}}
    forbidden = {**POL_COM_004, "policy_id": "P-F", "check": {"type": "forbidden_values", "field": "mode", "values": ["log_only"]}}
    out = rules.check("policy_rules", {"policies": [allowed, forbidden], "values": {"region": "APAC", "mode": "log_only"}})
    assert [r["result"] for r in out["results"]] == ["does_not_match_policy", "does_not_match_policy"]
    out = rules.check("policy_rules", {"policies": [allowed, forbidden], "values": {"region": ["EU", "US"], "mode": "block"}})
    assert [r["result"] for r in out["results"]] == ["matches_policy", "matches_policy"]


def test_time_window_spec_example():
    assert rules.check("time_window", {"reference": "last quarter", "case_date": "2026-10-15"}) == \
        {"passed": True, "from": "2026-07-01", "to": "2026-09-30", "rule": "previous_calendar_quarter"}
    assert rules.check("time_window", {"reference": "sometime", "case_date": "2026-10-15"}) == {"passed": False}


def test_time_window_previous_calendar_quarter():
    out = rules.check("time_window", {"reference": "As we agreed last quarter", "case_date": "2026-11-29"})
    assert (out["from"], out["to"]) == ("2026-07-01", "2026-09-30")
    assert rules.check("time_window", {"reference": "last quarter", "case_date": "2026-02-10"})["from"] == "2025-10-01"


@pytest.mark.parametrize("ref,rule,start,end", [
    ("this quarter", "current_quarter", "2026-10-01", "2026-12-31"),
    ("in the last 30 days", "last_n_days", "2026-09-15", "2026-10-15"),
    ("between 2026-01-05 and 2026-02-01", "explicit_range", "2026-01-05", "2026-02-01"),
    ("as of 2026-08-01", "as_of_date", None, "2026-08-01"),
    ("in August", "explicit_range", "2026-08-01", "2026-08-31"),
    ("in November", "explicit_range", "2025-11-01", "2025-11-30"),
])
def test_time_window_rules(ref, rule, start, end):
    out = rules.check("time_window", {"reference": ref, "case_date": "2026-10-15"})
    assert (out["rule"], out["from"], out["to"]) == (rule, start, end)


def test_policy_scope_spec_example():
    policy_input = example("7. Policy Agent (`policy`), in the consolidation layer", 2)
    policies = example("4.7 Policy registry read", 2)["policies"]
    out = rules.check("policy_scope", {"policies": policies, "requirements": policy_input["requirements"]})
    want = example("7. Policy Agent (`policy`), in the consolidation layer", 3)
    assert out["pairs"] == want["pairs"] and out["not_applicable"] == want["not_applicable"]
    assert [g["requirement"]["req_id"] for g in out["text_groups"]] == ["FR-04", "FR-07"] and out["rule_pairs"] == []


def test_policy_scope_by_product_area_and_field():
    sec = {**POL_SEC_017, "scope": {"product_areas": ["GenAI DLP"]}}
    com = {**POL_COM_004, "scope": {"product_areas": ["*"]}}
    reqs = [{"req_id": "FR-01", "text": "x", "product_area": "Email DLP", "fields": {"discount_percent": 30}}]
    out = rules.check("policy_scope", {"policies": [sec, com], "requirements": reqs})
    assert out["not_applicable"] == [{"req_id": "FR-01", "policy_id": "POL-SEC-017", "reason": "product area Email DLP is out of scope"}]
    assert out["rule_pairs"][0]["values"] == {"discount_percent": 30} and out["text_groups"] == []


def test_quote_verbatim():
    assert rules.check("quote_verbatim", {"quote": "Out of scope: text pasted into prompts.",
                                          "source": "Scope: file uploads. Out of scope: text pasted into prompts."})["passed"]
    assert not rules.check("quote_verbatim", {"quote": "Out of scope: pasted text", "source": "Out of scope: text pasted"})["passed"]
    claims = [{"text": "t", "source_id": "src-1", "block_id": "b2", "quote": "access to the full repository"},
              {"text": "u", "source_id": "part_1", "quote": "invented words"}]
    sources = [{"source_id": "src-1", "blocks": [{"block_id": "b2", "text": "gives the assistant access to the full repository, so"}]},
               {"part_id": "part_1", "role": "evidence", "llm_content": [{"type": "text", "text": "<part id=\"part_1\">\nreal words\n</part>"}]}]
    out = rules.check("quote_verbatim", {"claims": claims, "sources": sources})
    assert out["checked"] == 2 and [f["source_id"] for f in out["failed"]] == ["part_1"]


def test_value_enum_schema_coverage():
    assert rules.check("value_verbatim", {"value": "DLP-482", "source": "tracked in DLP-482"})["passed"]
    assert not rules.check("enum_valid", {"value": "maybe", "allowed": ["supports", "contradicts"]})["passed"]
    assert rules.check("schema_valid", {"object": {"queries": ["a"]}, "schema_id": "reqagent.step.research_query_plan/1.0"})["passed"]
    assert not rules.check("schema_valid", {"object": {"queries": []}, "schema_id": "reqagent.step.research_query_plan/1.0"})["passed"]
    out = rules.check("coverage", {"required": ["p1", "p2"], "present": ["p1", "p1", "p3"]})
    assert out == {"passed": False, "missing": ["p2"], "twice": ["p1"], "extra": ["p3"]}


def test_collect_marks():
    out = rules.check("collect", {"results": [{"req_id": "FR-07", "policy_id": "POL-SEC-017", "result": "does_not_match_policy",
                                               "reason": "only logs"}, {"req_id": "FR-04", "policy_id": "POL-SEC-017",
                                                                        "result": "matches_policy"}],
                                  "unchecked": [{"requirement": {"req_id": "FR-09"}, "policies": [POL_SEC_017]}]})
    assert [(f["req_id"], f["mark"]) for f in out["policy_flags"]] == [("FR-07", "does_not_match_policy"), ("FR-09", "policy_unchecked")]


def test_skip_if_and_repeat_if_conditions():
    scope = {"S1": {"output": {"record": None, "results": []}}, "S2": {"output": {"results": [{"doc_id": "d"}]}},
             "working_context": {"inputs": {"term": "Copilot Workspace plugin"}, "policies": []},
             "this": {"candidates": []}}
    assert rules.condition("S1.output.record == null", scope)
    assert rules.condition("S1.output.results is empty", scope) and rules.condition("S2.output.results is not empty", scope)
    assert rules.condition("this.candidates is empty", scope) and rules.condition("working_context.policies is empty", scope)
    hits = [{"text": "The Copilot Workspace plugin is an editor plugin."}]
    assert rules.condition("defines(S1.output.hits, working_context.inputs.term)",
                           scope | {"S1": {"output": {"hits": hits}}})
    assert not rules.defines_term([{"text": "Does your engine also cover the new Copilot Workspace plugin?"}], "Copilot Workspace plugin")
    with pytest.raises(rules.BadPath):
        rules.condition("the model thinks we should skip", scope)
    with pytest.raises(rules.BadPath):
        rules.resolve("S9.output.results", scope)


def test_resolve_paths():
    scope = {"working_context": {"evidence": [{"part_id": "p1", "role": "context", "llm_content": [{"type": "text", "text": "c"}]},
                                              {"part_id": "p2", "role": "evidence",
                                               "llm_content": [{"type": "text", "text": "<part id=\"p2\">\nAs we agreed.\n</part>"}]}]},
             "S3": {"output": {"results": [{"doc_id": "p2"}, {"doc_id": "x"}, {"doc_id": "y"}]}}, "evidence_ids": ["p2"]}
    assert rules.resolve("working_context.evidence[role=evidence][0].text", scope) == "As we agreed."
    assert rules.resolve("S3.output.results[not_evidence]", scope) == [{"doc_id": "x"}, {"doc_id": "y"}]
    assert rules.resolve("S3.output.results[:1] + S3.output.results[2:]", scope) == [{"doc_id": "p2"}, {"doc_id": "y"}]
    assert rules.resolve({"q": "working_context.evidence[0].part_id", "k": 3, "f": {"x": "S3.output.missing"}}, scope) == \
        {"q": "p1", "k": 3, "f": {}}


def test_rule_engine_meets_capability_interface():
    services = make_services(capabilities=[rules.RuleEngine()])
    ctx = make_ctx(services)
    r = services.registry.call("rules.check", {"op": "time_window", "reference": "last quarter", "case_date": "2026-10-15"}, ctx=ctx)
    assert r.status == "ok" and r.output["rule"] == "previous_calendar_quarter" and r.usage.llm_calls == 0
    bad = services.registry.call("rules.check", {"op": "make_it_pass"}, ctx=ctx)
    assert bad.status == "error" and bad.error.reason == "internal_error"
