"""Rule engine: code checks, with no model (multi-agent-layer-spec.md §4.8; plan Task 8.3).

Operations: quote_verbatim, value_verbatim, enum_valid, schema_valid, coverage, time_window, policy_rules,
policy_scope, collect, and skip_if / repeat_if, which the step runner uses through `condition`. `resolve` reads a
step's `input_from` paths. Rule-type policies (numeric_limit, allowed_values, forbidden_values) are judged here and
are final; a text policy is never judged here: policy_rules hands it back in `not_rule_type` (D23).

Paths: `working_context.<field>`, `S<n>.output.<field>` / `S<n>.input.<field>`, `this.<field>` (the step's own input,
in skip_if), `item.<field>` (in a for_each step). After a name: `.field`, `[0]`, `[:3]`, `[role=evidence]`, and
`[not_evidence]`, which drops the task's own evidence parts (they are never candidates, §6.1). `a + b` joins lists.
`.text` of an evidence part is its text without the part tag. Conditions: `<path> is empty`, `<path> is not empty`,
`<path> == null` (or != , with null, true, false, a number or a 'quoted' string) and `defines(<hits>, <term>)`."""
import calendar
import re
from datetime import date, timedelta

from pydantic import ValidationError

from reqagent.capabilities.base import Capability, CapabilityFailed
from reqagent.capabilities.schemas import (PolicyRulesInput, PolicyRulesOutput, PolicyScopeOutput, RuleCheckInput,
                                           RuleCheckOutput)
from reqagent.core.enums import ReasonCode

TOKEN = re.compile(r"\.?([A-Za-z_]\w*)|\[([^\]]*)\]")
PART_TAG = re.compile(r"</?part\b[^>]*>")


class BadPath(ValueError):
    pass


# --- paths and conditions ----------------------------------------------------------------------------------------
def part_text(part: dict) -> str:
    """The text of an evidence part, without its <part> tag."""
    return " ".join(PART_TAG.sub("", c.get("text", "")).strip() for c in part.get("llm_content", []) if c.get("type") == "text")


def item_id(x) -> str | None:
    if not isinstance(x, dict):
        return None
    return next((x[k] for k in ("doc_id", "part_id", "req_id", "policy_id", "source_id") if k in x), None)


def resolve(expr, scope: dict):
    if isinstance(expr, dict):
        return {k: v for k, v in ((k, resolve(v, scope)) for k, v in expr.items()) if v is not None}
    if isinstance(expr, list):
        return [resolve(x, scope) for x in expr]
    if not isinstance(expr, str):
        return expr
    if expr.startswith("'") and expr.endswith("'"):
        return expr[1:-1]
    if " + " in expr:
        out = []
        for v in (resolve(p.strip(), scope) for p in expr.split(" + ")):
            out += v if isinstance(v, list) else [] if v is None else [v]
        return out
    return _path(expr.strip(), scope)


def _path(expr: str, scope: dict):
    tokens = TOKEN.findall(expr)
    if not tokens or "".join(f".{n}" if n else f"[{b}]" for n, b in tokens).lstrip(".") != expr:
        raise BadPath(f"not a path: {expr!r}")
    root = tokens[0][0]
    if root not in scope:
        raise BadPath(f"{expr!r} reads {root!r}, which is not the working context or an earlier step")
    cur = scope[root]
    for name, bracket in tokens[1:]:
        if cur is None:
            return None
        if name:
            cur = _field(cur, name)
        elif bracket == "not_evidence":
            cur = [x for x in cur if item_id(x) not in scope.get("evidence_ids", ())]
        elif ":" in bracket:
            a, b = bracket.split(":")
            cur = cur[int(a) if a else None:int(b) if b else None]
        elif "=" in bracket:
            k, v = bracket.split("=", 1)
            cur = [x for x in cur if isinstance(x, dict) and str(x.get(k)) == v]
        else:
            i = int(bracket)
            cur = cur[i] if isinstance(cur, list) and -len(cur) <= i < len(cur) else None
    return cur


def _field(cur, name):
    if isinstance(cur, list):
        return [_field(x, name) for x in cur]
    if not isinstance(cur, dict):
        return None
    if name == "text" and "text" not in cur and "llm_content" in cur:
        return part_text(cur)
    return cur.get(name)


def condition(expr: str, scope: dict) -> bool:
    """skip_if and repeat_if: a code condition on step outputs. A model never decides which step runs next."""
    expr = expr.strip()
    if m := re.fullmatch(r"(.+?)\s+is\s+(not\s+)?empty", expr):
        value = resolve(m[1], scope)
        return bool(value) if m[2] else not value
    if m := re.fullmatch(r"(.+?)\s*(==|!=)\s*(null|true|false|-?\d+(?:\.\d+)?|'[^']*')", expr):
        value, lit = resolve(m[1], scope), m[3]
        words = {"null": None, "true": True, "false": False}
        want = words[lit] if lit in words else lit[1:-1] if lit.startswith("'") else float(lit)
        same = value == want if not isinstance(want, float) else value is not None and float(value) == want
        return same if m[2] == "==" else not same
    if m := re.fullmatch(r"'([^']*)'\s+(not\s+)?in\s+(.+)", expr):  # e.g. 'knowledge.search' not in task.tools
        found = m[1] in (resolve(m[3], scope) or [])
        return not found if m[2] else found
    if m := re.fullmatch(r"defines\((.+),\s*(.+)\)", expr):
        return defines_term(resolve(m[1], scope) or [], resolve(m[2], scope) or "")
    raise BadPath(f"not a condition: {expr!r}")


def defines_term(hits: list, term: str) -> bool:
    """Does any hit define the term ("X is …", "X means …", "X: …")? A question that only uses it does not."""
    if not term:
        return False
    pattern = re.compile(rf"{re.escape(term)}[\"”']?\s*(\(|is\b|are\b|means\b|refers to\b|stands for\b|:)", re.I)
    texts = [h.get("text", "") if isinstance(h, dict) else str(h) for h in hits]
    return any(pattern.search(t) and not t.rstrip().endswith("?") for t in texts)


# --- operations ----------------------------------------------------------------------------------------------------
def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def quote_verbatim(inputs: dict) -> dict:
    """One quote against one source, or every claim against its sources. Word for word; only spacing is normalised."""
    if "quote" in inputs:
        pos = _norm(inputs.get("source", "")).find(_norm(inputs["quote"]))
        return {"passed": pos >= 0 and bool(_norm(inputs["quote"])), "position": pos}
    texts = source_texts(inputs.get("sources", []))
    failed = []
    claims = inputs.get("claims", [])
    for c in claims:
        for quote, sid in _claim_quotes(c):
            src = texts.get(sid)
            if not quote or src is None or _norm(quote) not in _norm(src):
                failed.append({"claim": c.get("text") or c.get("req_id") or sid, "source_id": sid, "quote": quote,
                               "why": "no such source" if src is None else "not word for word" if quote else "no quote"})
    return {"passed": not failed, "checked": len(claims), "failed": failed}


def _claim_quotes(c: dict) -> list[tuple[str, str]]:
    out = []
    if "quote" in c:
        sid = c.get("source_id", "")
        out.append((c["quote"], f"{sid}-{c['block_id']}" if c.get("block_id") else sid))
    if "requirement_quote" in c and c.get("checked_by") != "code":
        out.append((c["requirement_quote"], c["req_id"]))
    if "policy_quote" in c and c.get("checked_by") != "code":
        out.append((c["policy_quote"], c["policy_id"]))
    return out


def source_texts(sources: list) -> dict[str, str]:
    """ID -> text for every kind of source: evidence parts, search hits, live records, page blocks, requirements, policies."""
    out = {}
    for s in sources:
        if not isinstance(s, dict):
            continue
        if "blocks" in s:  # a stored page: each block by itself, and the whole page
            for b in s["blocks"]:
                out[f"{s['source_id']}-{b['block_id']}"] = b["text"]
            out[s["source_id"]] = " ".join(b["text"] for b in s["blocks"])
            continue
        sid = item_id(s)
        if sid is None:
            continue
        text = s.get("text") or s.get("statement") or (part_text(s) if "llm_content" in s else "")
        if text and sid not in out:
            out[sid] = text
    return out


def value_verbatim(inputs: dict) -> dict:
    return {"passed": str(inputs["value"]) in str(inputs.get("source", ""))}


def enum_valid(inputs: dict) -> dict:
    values = inputs["value"] if isinstance(inputs["value"], list) else [inputs["value"]]
    bad = [v for v in values if v not in inputs["allowed"]]
    return {"passed": not bad, "invalid": bad}


def schema_valid(inputs: dict) -> dict:
    from reqagent.core.schema_registry import REGISTRY, load_all

    load_all()
    if inputs["schema_id"] not in REGISTRY:
        return {"passed": False, "errors": [f"unknown schema {inputs['schema_id']}"]}
    try:
        REGISTRY[inputs["schema_id"]].model.model_validate(inputs["object"])
        return {"passed": True, "errors": []}
    except ValidationError as e:
        return {"passed": False, "errors": [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()]}


def coverage(inputs: dict) -> dict:
    present = list(inputs.get("present", []))
    missing = [i for i in inputs["required"] if i not in present]
    twice = sorted({i for i in present if present.count(i) > 1})
    extra = sorted({i for i in present if i not in inputs["required"]})
    return {"passed": not (missing or twice or extra), "missing": missing, "twice": twice, "extra": extra}


MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}


def _quarter(d: date) -> tuple[date, date]:
    first = date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)
    last_month = first.month + 2
    return first, date(d.year, last_month, calendar.monthrange(d.year, last_month)[1])


def time_window(inputs: dict) -> dict:
    """A time reference, resolved against the case date (GAP-017 rules)."""
    ref = _norm(inputs.get("reference") or "").lower()
    case_date = date.fromisoformat(str(inputs["case_date"])) if inputs.get("case_date") else None
    if not ref or case_date is None:
        return {"passed": False}
    iso = re.findall(r"\d{4}-\d{2}-\d{2}", ref)
    if re.search(r"\b(last|previous|prior) (calendar )?quarter\b", ref):
        first, _ = _quarter(case_date)
        start, end = _quarter(first - timedelta(days=1))
        return {"passed": True, "from": start.isoformat(), "to": end.isoformat(), "rule": "previous_calendar_quarter"}
    if re.search(r"\b(this|current) quarter\b", ref):
        start, end = _quarter(case_date)
        return {"passed": True, "from": start.isoformat(), "to": end.isoformat(), "rule": "current_quarter"}
    if m := re.search(r"\b(last|past) (\d+) days\b", ref):
        return {"passed": True, "from": (case_date - timedelta(days=int(m[2]))).isoformat(), "to": case_date.isoformat(),
                "rule": "last_n_days"}
    if re.search(r"\bas of\b", ref) and len(iso) == 1:
        return {"passed": True, "from": None, "to": iso[0], "rule": "as_of_date"}
    if len(iso) == 2:
        return {"passed": True, "from": min(iso), "to": max(iso), "rule": "explicit_range"}
    if m := re.search(r"\bin (" + "|".join(MONTHS) + r")(?: (\d{4}))?\b", ref):
        month = MONTHS[m[1]]
        year = int(m[2]) if m[2] else case_date.year if month <= case_date.month else case_date.year - 1
        return {"passed": True, "from": date(year, month, 1).isoformat(),
                "to": date(year, month, calendar.monthrange(year, month)[1]).isoformat(), "rule": "explicit_range"}
    return {"passed": False}


def _judge(policy: dict, values: dict) -> tuple[str, str]:
    check, f = policy["check"], policy["check"].get("field")
    if f not in values or values[f] is None:
        return "not_applicable", f"no {f} field"
    v = values[f]
    if check["type"] == "numeric_limit":
        if check.get("max") is not None and float(v) > float(check["max"]):
            return "does_not_match_policy", f"{f} {v} is above the maximum of {_num(check['max'])}."
        if check.get("min") is not None and float(v) < float(check["min"]):
            return "does_not_match_policy", f"{f} {v} is below the minimum of {_num(check['min'])}."
        return "matches_policy", f"{f} {v} is within the limit."
    given = v if isinstance(v, list) else [v]
    if check["type"] == "allowed_values":
        bad = [x for x in given if x not in check["values"]]
        return ("does_not_match_policy", f"{f} {', '.join(map(str, bad))} is not an allowed value.") if bad else \
            ("matches_policy", f"{f} {v} is an allowed value.")
    bad = [x for x in given if x in check["values"]]  # forbidden_values
    return ("does_not_match_policy", f"{f} {', '.join(map(str, bad))} is a forbidden value.") if bad else \
        ("matches_policy", f"{f} {v} is not a forbidden value.")


def _num(x):
    return int(x) if float(x).is_integer() else x


def policy_rules(inputs: dict) -> dict:
    """Rule-type policies, by code; the result is final. Text policies go back in not_rule_type, unjudged."""
    p = PolicyRulesInput.model_validate(inputs)
    pairs = [(None, pol.model_dump(), p.values) for pol in p.policies] + \
        [(pr.req_id, pr.policy.model_dump(), pr.values) for pr in p.pairs]
    results, not_rule = [], []
    for about, pol, values in pairs:
        if pol["check"]["type"] == "text":
            not_rule.append(pol["policy_id"])
            continue
        result, reason = _judge(pol, values)
        results.append({"policy_id": pol["policy_id"], "version": pol["version"], "about": about, "result": result,
                        "checked_by": "code", "reason": reason})
    return PolicyRulesOutput(passed=True, results=results, not_rule_type=sorted(set(not_rule))).model_dump(exclude_none=True)


def policy_scope(inputs: dict) -> dict:
    """Which policies apply to which requirement: the product area is in the policy's scope and, for a rule-type
    policy, the requirement has the field the rule checks."""
    pairs, na, rule_pairs, groups = [], [], [], {}
    for req in inputs.get("requirements", []):
        for pol in inputs.get("policies", []):
            areas = pol.get("scope", {}).get("product_areas", ["*"])
            kind = pol["check"]["type"]
            if "*" not in areas and req.get("product_area") not in areas:
                na.append({"req_id": req["req_id"], "policy_id": pol["policy_id"],
                           "reason": f"product area {req.get('product_area')} is out of scope"})
            elif kind != "text" and pol["check"].get("field") not in req.get("fields", {}):
                na.append({"req_id": req["req_id"], "policy_id": pol["policy_id"], "reason": f"no {pol['check']['field']} field"})
            else:
                pairs.append({"req_id": req["req_id"], "policy_id": pol["policy_id"], "check_type": kind})
                brief = {k: pol[k] for k in ("policy_id", "version", "kind", "title", "statement", "check")}
                if kind == "text":
                    groups.setdefault(req["req_id"], {"requirement": {k: req.get(k) for k in ("req_id", "text")} |
                                                      {"fields": req.get("fields", {})}, "policies": []})["policies"].append(brief)
                else:
                    rule_pairs.append({"req_id": req["req_id"], "policy": brief, "values": req.get("fields", {})})
    PolicyScopeOutput(pairs=pairs, not_applicable=na)
    return {"passed": True, "pairs": pairs, "not_applicable": na, "rule_pairs": rule_pairs, "text_groups": list(groups.values())}


def collect(inputs: dict) -> dict:
    """The marks: every does_not_match_policy result, and policy_unchecked for what the deadline left unjudged (D32)."""
    flags = [{"req_id": r.get("req_id") or r.get("about"), "policy_id": r["policy_id"], "mark": "does_not_match_policy",
              "reason": r.get("reason")} for r in inputs.get("results", []) if r.get("result") == "does_not_match_policy"]
    for group in inputs.get("unchecked", []):
        flags += [{"req_id": group["requirement"]["req_id"], "policy_id": p["policy_id"], "mark": "policy_unchecked",
                   "reason": "the Policy Agent's deadline was reached before this requirement was judged"} for p in group["policies"]]
    return {"passed": True, "policy_flags": flags}


OPS = {"quote_verbatim": quote_verbatim, "value_verbatim": value_verbatim, "enum_valid": enum_valid,
       "schema_valid": schema_valid, "coverage": coverage, "time_window": time_window, "policy_rules": policy_rules,
       "policy_scope": policy_scope, "collect": collect,
       "skip_if": lambda i: {"passed": condition(i["condition"], i["scope"])},
       "repeat_if": lambda i: {"passed": condition(i["condition"], i["scope"])}}


def check(op: str, inputs: dict) -> dict:
    if op not in OPS:
        raise CapabilityFailed(ReasonCode.internal_error, f"unknown rule operation {op}")
    return OPS[op](inputs)


class RuleEngine(Capability):
    """rules.check: one rule operation per call (§4.8)."""
    call_name = "rules.check"
    capability = "rule_engine"
    input_model = RuleCheckInput
    output_model = RuleCheckOutput
    spend = None
    binding = {"rule_engine": None}  # code only: no permission at all (§2.11.3)

    def run(self, inputs, ctx):
        data = inputs.model_dump()
        op = data.pop("op")
        try:
            return ctx.run_component(f"rules.{op}", lambda: check(op, data), data)
        except (KeyError, TypeError, ValueError, ValidationError) as e:
            raise CapabilityFailed(ReasonCode.internal_error, f"rules.{op}: bad input ({e})") from None
