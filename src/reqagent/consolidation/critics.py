"""K5 Critics (consolidation-layer-spec.md K5): the quality of the requirements as a set. Rule checks first (code), then
one model step (`critic_review@1.0.0`, `structured`) for what code can't judge. Critics never block.

| Check | Kind | Finds |
| vague_terms | rule | words from the vague-terms list in configuration (D26) |
| acceptance_criteria_present | rule | functional requirements with no acceptance criteria |
| every_topic_covered | rule | a topic with neither a requirement nor an open question |
| duplicate_ids_or_fields | rule | two requirements with the same tracked_in and channel |
| unconfirmed_basis, conflicting_requirements, ambiguity | model | as the spec says |

The model sees at most `per_call` requirements (§8: 1 call per 40); the rest are checked by rules only, and listed. A
model finding must name requirements of the call and thoughts that exist; a bad answer is repaired once, then the bad
findings are dropped. Fixable findings go back to the drafter once, per topic, with the findings listed; a re-drafted
requirement is taken only if it passes the rationale checks and its acceptance criteria come from a source. Open findings
become critic notes."""
import json
import re

from pydantic import ValidationError

from reqagent.consolidation import Failed, brain, keys
from reqagent.consolidation import schemas as s
from reqagent.core.enums import ReasonCode
from reqagent.gateways.model_gateway import ModelCallFailed

STEP = "critique_requirements"
PER_CALL = 40
MODEL_CHECKS = {"unconfirmed_basis", "conflicting_requirements", "ambiguity"}
NO_CRITERIA = "No source states the expected behaviour."


def rule_findings(reqs: list[s.Requirement], intake: s.Intake, config) -> list[s.CriticFinding]:
    out = []
    add = lambda **kw: out.append(s.CriticFinding(finding_id="", **kw))  # noqa: E731 - IDs are given in the end
    for r in reqs:
        texts = " ".join([r.statement, *r.acceptance_criteria])
        found = [t for t in config.vague_terms if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", texts, re.I)]
        if found:
            add(check="vague_terms", req_id=r.req_id, severity="minor", fixable=False,
                note=f"{r.req_id} uses vague terms: " + ", ".join(f'"{t}"' for t in found))
    for r in reqs:
        if r.type == "functional" and not r.acceptance_criteria:
            add(check="acceptance_criteria_present", req_id=r.req_id, severity="minor", fixable=True)
    covered = {t for r in reqs for t in r.topic_ids}
    for t in intake.topics:
        if t.topic_id not in covered and not t.open_question:
            add(check="every_topic_covered", severity="minor", fixable=False,
                note=f"Topic {t.topic_id} has neither a requirement nor an open question.")
    for i, a in enumerate(reqs):
        for b in reqs[i + 1:]:
            same = [a.fields.get(k) for k in ("tracked_in", "channel")]
            if all(same) and same == [b.fields.get(k) for k in ("tracked_in", "channel")]:
                add(check="duplicate_ids_or_fields", req_ids=[a.req_id, b.req_id], severity="minor", fixable=False,
                    note=f"{a.req_id} and {b.req_id} have the same tracked_in and channel.")
    return out


def _problems(findings: list, reasoning, req_ids: set[str]) -> list[str]:
    thoughts = {t.n for t in reasoning.steps}
    errs = [f"thought {t.n} names {r}, which is not a requirement of the input" for t in reasoning.steps for r in t.refs if r not in req_ids]
    for i, f in enumerate(findings):
        errs += _finding_problems(i, f, req_ids, thoughts)
    return errs


def _finding_problems(i: int, f, req_ids: set[str], thoughts: set[int]) -> list[str]:
    named = [f.req_id] if f.req_id else (f.req_ids or [])
    errs = []
    if f.check not in MODEL_CHECKS:
        errs.append(f"finding {i + 1}: {f.check} is a rule check, not yours")
    if not named or (f.req_id and f.req_ids) or set(named) - req_ids:
        errs.append(f"finding {i + 1}: name existing requirements in req_id or req_ids, not {named}")
    if not f.reasoning_steps or set(f.reasoning_steps) - thoughts:
        errs.append(f"finding {i + 1}: reasoning_steps {f.reasoning_steps} must name existing thoughts")
    return errs


def model_findings(reqs: list[s.Requirement], intake: s.Intake, *, gateway, config, run_id, per_call=PER_CALL):
    """The model step on the first `per_call` of `reqs`. Returns (findings, reasoning, calls, rules_only)."""
    batch, rest = reqs[:per_call], [r.req_id for r in reqs[per_call:]]
    if not batch:
        return [], None, 0, rest
    module, _ = brain.module(config, STEP)
    ids = {r.req_id for r in batch}
    base = {"requirements": [r.model_dump(mode="json", by_alias=True) for r in batch],
            "topics": [t.model_dump(mode="json") for t in intake.topics],
            "open_questions": [t.open_question for t in intake.topics if t.open_question]}
    errors, found, reasoning = [], [], None
    for calls in (1, 2):
        try:
            raw = gateway.run(module, base | {"errors": errors}, step=STEP, case_id=intake.case_id, run_id=run_id)
            reasoning = s.Reasoning.model_validate(raw["reasoning"])
            found = [brain.ModelFinding.model_validate(f) for f in raw.get("findings", [])]
            errors = _problems(found, reasoning, ids)
        except ModelCallFailed as e:
            if e.reason not in (ReasonCode.invalid_reply, ReasonCode.limit_reached):
                raise Failed(e.reason, e.detail) from e
            errors, found, reasoning = [f"the answer did not parse: {e.detail}"], [], None
            if e.reason == ReasonCode.limit_reached:
                break
        except (ValidationError, KeyError) as e:
            errors, found, reasoning = [f"the answer does not fit the output schema: {str(e).splitlines()[0]}"], [], None
        if not errors:
            break
    if reasoning is None:  # no usable answer: every requirement was checked by rules only
        return [], None, calls, [r.req_id for r in reqs]
    thoughts = {t.n for t in reasoning.steps}
    kept = [f for i, f in enumerate(found) if not _finding_problems(i, f, ids, thoughts)]
    return [s.CriticFinding(finding_id="", **f.model_dump()) for f in kept], reasoning, calls, rest


def critique(reqs: list[s.Requirement], intake: s.Intake, *, gateway, config, objects, run_id, per_call=PER_CALL, changed=None):
    """Rules on the whole set. The model sees the whole set too: conflicts are a set-level check (§5.4), so they are kept
    wherever they are; its per-requirement findings are kept only for the requirements drafted this round (`changed`; all
    of them by default). Returns (the critic report, model calls, requirements checked by rules only)."""
    rules = rule_findings(reqs, intake, config)
    found, reasoning, calls, rules_only = model_findings(reqs, intake, gateway=gateway, config=config, run_id=run_id, per_call=per_call)
    if changed is not None:
        found = [f for f in found if f.check == "conflicting_requirements" or f.req_id in changed]
        rules_only = [r for r in rules_only if r in changed]
    numbered = [f.model_copy(update={"finding_id": f"cr-r{intake.round}-{n:02d}"}) for n, f in enumerate(rules + found, start=1)]
    key = None
    if reasoning is not None:
        key = keys.reasoning(intake.case_id, intake.round, "critics")
        objects.put(key, json.dumps(reasoning.model_dump(mode="json")).encode(), write_once=False)
    report = s.CriticReport(rule_findings=numbered[:len(rules)], model_findings=numbered[len(rules):], reasoning=reasoning, reasoning_ref=key)
    return report, calls, rules_only


def fix_pass(report: s.CriticReport, reqs: list[s.Requirement], *, redraft, check, changed=None):
    """Fixable findings go back to the drafter once per topic, with the findings listed. A re-drafted requirement is taken
    whole if `check(requirement)` (the rationale checks and the source of its acceptance criteria) finds nothing; a
    finding is fixed when that version closes it. In a revision round only the requirements drafted this round (`changed`)
    go back: the others had their fix pass already. Returns (requirements, CriticFixes, calls)."""
    by_id = {r.req_id: r for r in reqs}
    findings = report.rule_findings + report.model_findings
    topics: dict[str, list[s.CriticFinding]] = {}
    for f in findings:
        if f.fixable and f.req_id in by_id and (changed is None or f.req_id in changed):
            topics.setdefault(by_id[f.req_id].topic_ids[0], []).append(f)
    fixed, not_fixed = [], []
    for topic_id, items in topics.items():
        errors = [f"{f.finding_id} ({f.check}) on {f.req_id}: add acceptance criteria only where a source states the expected "
                  f"behaviour" if f.check == "acceptance_criteria_present" else f"{f.finding_id} ({f.check}) on {f.req_id}: {f.note}"
                  for f in items]
        again = redraft(topic_id, errors)
        for rid in dict.fromkeys(f.req_id for f in items):
            old = by_id[rid]
            new = next((x for x in (again.requirements if again else []) if x.req_id == rid), None)
            failed = check(new) if new else []
            if new and not failed:
                by_id[rid] = new
            for f in (f for f in items if f.req_id == rid):
                if new is None or failed:
                    reason = f"The re-drafted requirement failed the checks: {', '.join(failed)}." if failed else "The drafter gave no new version."
                elif f.check == "acceptance_criteria_present":
                    reason = None if new.acceptance_criteria else NO_CRITERIA
                else:
                    reason = None if (new.statement, new.acceptance_criteria) != (old.statement, old.acceptance_criteria) else \
                        "The re-drafted requirement did not change."
                if reason:
                    not_fixed.append(s.NotFixed(finding_id=f.finding_id, req_id=rid, reason=reason))
                elif f.check == "acceptance_criteria_present":
                    fixed.append(s.Fixed(finding_id=f.finding_id, req_id=rid, acceptance_criteria=new.acceptance_criteria))
                else:
                    fixed.append(s.Fixed(finding_id=f.finding_id, req_id=rid, acceptance_criteria=new.acceptance_criteria,
                                         statement=new.statement if new.statement != old.statement else None))
    done = {f.finding_id for f in fixed}
    notes = sorted(f.finding_id for f in findings if f.finding_id not in done)
    return [by_id[r.req_id] for r in reqs], s.CriticFixes(fixed=fixed, not_fixed=not_fixed, critic_notes=notes), len(topics)
