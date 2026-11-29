"""Mock answers for the agents' model steps (multi-agent-layer-spec.md §4.3, §6, §7). Each step's inputs arrive as the
text the prompt builder rendered (<part>, <record>, <candidate>, <page>, <policy>, <requirement>); these mocks read them
back and answer by word overlap, quoting only sentences copied from those inputs.

- live_statement_check: an evidence part that shares two or more words with a record field `supports` it, quoting that
  field's best sentence; a question, or a part that shares less, `does_not_address` it. It never says `contradicts`.
- precedent_match: a past record (a candidate that isn't a case part) sharing two or more words with the statement is a
  match (full when it shares most of its words); the statement is then `supports` and the summary `confirmed`, else
  `does_not_address` and `no_record`.
- research_query_plan: the term itself, then variants of it not in failed_queries.
- research_draft: the meaning is the sentence (not a question) of a page block or case hit sharing the most words with
  the term; no such sentence, no meaning.
- policy_judge: a policy sharing no word with the requirement is `not_applicable`; one where the requirement says
  "not <word>" of a word the policy requires is `does_not_match_policy`; any other is `matches_policy`.
Judgments a real model makes (contradictions, policy fit) are these simple rules; each reason says it is the mock's."""
import json
import re

from reqagent.gateways.mock_model import MOCKS
from reqagent.gateways.mock_steps._text import best_sentence, is_question, parts, sentences, tagged, words

MOCK = "Mock model rule:"


def _conclusion(pairs) -> str:
    return "; ".join(f"{i} {label}" for i, label in pairs) + "." if pairs else "No evidence parts to judge."


def _record(rendered: str) -> dict[str, str]:
    """record.<field> -> its text, as the prompt shows the record (title, status, then one line per field)."""
    rec = next(iter(tagged("record", rendered)), None)
    fields, last = {}, None
    for line in (rec or {}).get("body", "").split("\n"):
        if m := re.match(r"^([a-z_][a-z0-9_]*): (.*)$", line):
            last = m.group(1)
            fields[last] = m.group(2)
        elif last:
            fields[last] += "\n" + line
    return fields


def _chunks(value: str) -> list[str]:
    """Sentences, also cut at commas: a list field is shown joined by ", " but checked joined by " "."""
    return [c for s in sentences(value) for c in re.split(r",\s+", s) if c]


def live_statement_check(inp: dict) -> dict:
    record = _record(inp["record"])
    steps = [{"n": 1, "thought": f'The record is titled "{record["title"]}".', "refs": ["record.title"]}] \
        if record.get("title") and '"' not in record["title"] else []
    verdicts = []
    for p in (p for p in parts(inp["evidence"]) if not p["context"]):
        mine = words(p["text"])
        best = max(((len(mine & words(c)), f, c) for f, v in record.items() if f != "status" for c in _chunks(v)),
                   key=lambda x: x[0], default=(0, "title", ""))
        n = len(steps) + 1
        if best[0] >= 2 and not is_question(p["text"]):
            shared, field, quote = best
            said = f': "{quote}"' if '"' not in quote else ""
            steps.append({"n": n, "thought": f"{p['part_id']} shares {shared} words with record.{field}{said}.",
                          "refs": [p["part_id"], f"record.{field}"]})
            verdicts.append({"part_id": p["part_id"], "verdict": "supports", "record_field": field, "quote": quote,
                             "reason": f"{MOCK} the statement shares {shared} words with the record's {field}.", "reasoning_steps": [n]})
        else:
            steps.append({"n": n, "thought": f"{p['part_id']} asks a question or shares too few words with the record.",
                          "refs": [p["part_id"]]})
            verdicts.append({"part_id": p["part_id"], "verdict": "does_not_address", "record_field": "title", "quote": "",
                             "reason": f"{MOCK} a question, or too few words in common with the record.", "reasoning_steps": [n]})
    return {"reasoning": {"steps": steps, "conclusion": _conclusion((v["part_id"], v["verdict"]) for v in verdicts)},
            "verdicts": verdicts, "values": {}}


def precedent_match(inp: dict) -> dict:
    candidates = [c for c in tagged("candidate", inp["candidates"]) if c.get("kind") != "part"]  # past records only
    steps, verdicts, matches = [], [], {}
    for p in (p for p in parts(inp["evidence"]) if not p["context"]):
        mine, hits = words(p["text"]), []
        for c in candidates:
            quote, shared = best_sentence(c["body"], mine)
            if len(mine & words(c["body"])) >= 2:
                hits.append(c["id"])
                full = len(mine & words(c["body"])) * 5 >= len(words(c["body"])) * 3
                matches.setdefault(c["id"], {"doc_id": c["id"], "match": "full" if full else "partial", "quote": quote})
        n = len(steps) + 1
        said = "; ".join(f'{h} says "{matches[h]["quote"]}"' for h in hits if '"' not in matches[h]["quote"])
        steps.append({"n": n, "thought": f"{p['part_id']} shares words with {said}." if hits else
                      f"{p['part_id']}: no past record shares enough words with it.", "refs": [p["part_id"], *hits]})
        verdicts.append({"part_id": p["part_id"], "verdict": "supports" if hits else "does_not_address", "source_ids": hits,
                         "reason": f"{MOCK} past records sharing two or more words: {', '.join(hits) or 'none'}.", "reasoning_steps": [n]})
    return {"reasoning": {"steps": steps, "conclusion": _conclusion((v["part_id"], v["verdict"]) for v in verdicts)},
            "matches": list(matches.values()), "verdicts": verdicts,
            "summary_verdict": "confirmed" if matches else "no_record", "values": {}}


def research_query_plan(inp: dict) -> dict:
    term = inp["term"].strip()
    failed = set(json.loads(inp.get("failed_queries") or "null") or [])
    options = [term, f"{term} documentation", f"what is {term}", f"{term} overview"]
    return {"queries": [q for q in options if q not in failed][:3] or [f"{term} definition"]}


def research_draft(inp: dict) -> dict:
    term = words(inp["term"]) or {w.lower() for w in inp["term"].split()}
    own = [p for p in parts(inp["evidence"]) if not p["context"]]
    sources = [(page["source"], b["id"].removeprefix(f"{page['source']}-"), b["body"])
               for page in tagged("page", inp["pages"]) for b in tagged("block", page["body"])]
    sources += [(c["id"], None, c["body"]) for c in tagged("candidate", inp["case_hits"]) if c["id"] not in {p["part_id"] for p in own}]
    scored = [((s, len(words(s) & term)), sid, block) for sid, block, text in sources
              for s in sentences(text) if not is_question(s)]  # a question explains nothing
    best = max(scored, key=lambda x: x[0][1], default=None)
    found = best is not None and best[0][1] > 0
    sentences_, meaning, here = [], None, None
    if found:
        (meaning, _), sid, block = best
        sentences_.append({"text": meaning, "source_id": sid, "block_id": block, "quote": meaning})
        asked = next((p for p in own if words(p["text"]) & term), None)
        if asked:
            quote, _ = best_sentence(asked["text"], term)
            here = f"Raised in the case: {quote}"
            sentences_.append({"text": here, "source_id": asked["part_id"], "quote": quote})
    verdicts = [{"part_id": p["part_id"], "verdict": "not_related" if found and is_question(p["text"]) else "does_not_address",
                 "source_ids": [best[1]] if found else [],
                 "reason": f"{MOCK} a question uses the term but states nothing about it." if found and is_question(p["text"]) else
                 f"{MOCK} the sources explain the term but don't judge the statement." if found else
                 f"{MOCK} no source explains the term."} for p in own]
    return {"reasoning": f"{MOCK} find the sentence that explains the term, then judge each statement against it.",  # internal mode
            "meaning": meaning, "meaning_in_this_case": here, "sentences": sentences_, "verdicts": verdicts, "values": {}}


def policy_judge(inp: dict) -> dict:
    req = next(iter(tagged("requirement", inp["requirement"])))
    rid, text = req["id"], req["body"].rsplit("\nfields: ", 1)[0]
    steps, results = [], []
    for pol in tagged("policy", inp["policies"]):
        shared = words(text) & words(pol["body"])
        negated = sorted(w for w in shared if re.search(rf"\bnot {re.escape(w)}\b", text, re.I)
                         and not re.search(rf"\bnot {re.escape(w)}\b", pol["body"], re.I))
        key = set(negated[:1]) or shared
        rq, pq = best_sentence(text, key)[0] or text, best_sentence(pol["body"], key)[0] or pol["body"]
        result = "not_applicable" if not shared else "does_not_match_policy" if negated else "matches_policy"
        why = {"not_applicable": "the requirement shares no word with the policy",
               "does_not_match_policy": f'the requirement says "not {negated[0]}" where the policy requires it' if negated else "",
               "matches_policy": f"the requirement shares {', '.join(sorted(shared))} with the policy and negates none"}[result]
        n = len(steps) + 1
        steps.append({"n": n, "thought": f'{rid} says "{rq}"; {pol["id"]} says "{pq}".' if '"' not in rq + pq else
                      f"{rid} compared with {pol['id']}.", "refs": [rid, pol["id"]]})
        results.append({"req_id": rid, "policy_id": pol["id"], "version": pol["version"], "result": result,
                        "requirement_quote": rq, "policy_quote": pq, "reason": f"{MOCK} {why}.", "checked_by": "agent",
                        "reasoning_steps": [n]})
    return {"reasoning": {"steps": steps, "conclusion": "; ".join(f"{rid} {r['result']} for {r['policy_id']}" for r in results) + "."},
            "results": results}


MOCKS.update({"live_statement_check": live_statement_check, "precedent_match": precedent_match,
              "research_query_plan": research_query_plan, "research_draft": research_draft, "policy_judge": policy_judge})
