"""K3 Rationale and value checks (consolidation-layer-spec.md K3; architecture-overview.md §3.1). Code only.

| Check | Rule |
| sources_verbatim | every evidence, finding, policy and decision step's quote occurs word for word in its source |
| inference_cites_earlier_steps | every inference names earlier, existing steps in `from` |
| no_new_facts_in_inference | an inference has no ticket ID, number or system name that isn't in the steps it rests on |
| statement_values_in_steps | every ID, number and named system in the statement and fields appears in a step |
| rests_on_evidence_or_decision | at least one evidence step on a visible part, or a decision step |
| no_made_up_values | criticality is empty unless a step's quote states it (estimate is refused by the schema) |
| failed_task_marks_unverified | a step citing a failed task makes the requirement unverified (a mark, not a rebuild) |

A failing requirement goes back to the drafter once with its failed checks (D3). If it fails again it keeps only its
passing steps and is marked unverified with the failed checks as the reason; a made-up criticality is cleared. A
requirement with no passing step left can't be stated at all, so it is dropped (its topic is then "not drafted")."""
import re
from dataclasses import dataclass, field

from reqagent.consolidation import schemas as s

# ponytail: a "named system" is a word with two capitals (GenAI, CISO) or an ID (DLP-482); a real NER model would catch
# plain capitalised product names ("Copilot") too.
FACT = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d+\b|\b\d+(?:\.\d+)?\b|\b[A-Za-z0-9]*[A-Z][a-z0-9]*[A-Z][A-Za-z0-9]*\b")
# ponytail: words by which a quote states how critical something is; a list in configuration when someone owns it.
CRITICAL = re.compile(r"\b(must|critical|mandatory|required|essential|blocker|top priority|high priority)\b", re.I)
STEP_CHECKS = ("sources_verbatim", "inference_cites_earlier_steps", "no_new_facts_in_inference")


def _norm(text: str) -> str:
    return " ".join(text.split())


@dataclass
class Context:
    intake: s.Intake
    src: object  # intake.Sources
    policies: object  # the policy registry, read-only

    def source_text(self, step: s.RationaleStep) -> str | None:
        """The text a step's quote must occur in, or None when the source can't be found."""
        x = step.source
        if step.type == "evidence":
            part = self.src.parts.get(x.part_id)
            return part.text if part else None
        if step.type == "finding":
            doc = self.src.docs.get(x.task_id)
            if doc is None:
                return None
            if x.source_id == "search_record":
                answer, record = doc.get("answer") or {}, doc.get("search_record") or {}
                return " ".join(filter(None, [answer.get("summary_verdict"), record.get("note")]))
            return next((y["quote"] for y in doc.get("sources", []) if y["source_id"] == x.source_id), None)
        if step.type == "policy":
            try:
                return self.policies.get(x.policy_id, x.version).statement
            except (KeyError, LookupError):
                return None
        return next((f.comment for f in self.intake.feedback if f.feedback_id == x.feedback_id), None)

    def visible(self, part_id: str) -> bool:
        p = self.src.parts.get(part_id)
        return bool(p) and not p.quarantined and p.kind != "metadata" and "hidden" not in p.flags

    def context_words(self) -> str:
        f = self.intake.case_facts
        return " ".join(filter(None, [f.company, f.product_area]))


@dataclass
class Fails:
    steps: list[tuple[str, int]] = field(default_factory=list)  # (check, step n)
    requirement: list[str] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return list(dict.fromkeys([c for c, _ in self.steps] + self.requirement))


def _facts(text: str) -> set[str]:
    return set(FACT.findall(text))


def failures(r: s.Requirement, ctx: Context) -> Fails:
    out = Fails()
    steps = {x.n: x for x in r.rationale}
    for x in r.rationale:
        if x.type == "inference":
            if not x.from_ or any(n >= x.n or n not in steps for n in x.from_):
                out.steps.append(("inference_cites_earlier_steps", x.n))
                continue
            names, seen = list(x.from_), set()
            while names:  # the steps it rests on, and theirs
                n = names.pop()
                if n not in seen and n in steps:
                    seen.add(n)
                    names += steps[n].from_ or []
            known = " ".join(f"{steps[n].text} {steps[n].source.quote if steps[n].source else ''}" for n in seen)
            if any(f not in known for f in _facts(x.text)):
                out.steps.append(("no_new_facts_in_inference", x.n))
        elif x.type == "finding" and x.source.task_id in ctx.src.failed:
            continue  # a failed task's result can't be read: the requirement is marked unverified instead
        else:
            text = ctx.source_text(x)
            if text is None or _norm(x.source.quote) not in _norm(text):
                out.steps.append(("sources_verbatim", x.n))
    known = _known(r, ctx)
    values = [r.statement, *(str(v) for v in r.fields.values())]
    if any(f not in known for v in values for f in _facts(v)):
        out.requirement.append("statement_values_in_steps")
    if not any((x.type == "evidence" and ctx.visible(x.source.part_id)) or x.type == "decision" for x in r.rationale):
        out.requirement.append("rests_on_evidence_or_decision")
    if r.criticality and not any(x.source and CRITICAL.search(x.source.quote) for x in r.rationale):
        out.requirement.append("no_made_up_values")
    return out


def _known(r: s.Requirement, ctx: Context) -> str:
    return " ".join(f"{x.text} {x.source.quote if x.source else ''}" for x in r.rationale) + " " + ctx.context_words()


def fix_failures(r: s.Requirement, intake: s.Intake, src, *, policies) -> list[str]:
    """The K5 fix pass's check of a re-drafted requirement: the checks above, and `acceptance_criteria_in_steps`: its
    acceptance criteria state no ID, number or named system that no step has (they come from a source, K2)."""
    ctx = Context(intake, src, policies)
    names = failures(r, ctx).names
    known = _known(r, ctx)
    new_fact = any(not re.search(rf"(?<!\w){re.escape(f)}(?!\w)", known) for c in r.acceptance_criteria for f in _facts(c))
    return names + (["acceptance_criteria_in_steps"] if new_fact else [])


def _keep_passing(r: s.Requirement, fails: Fails) -> tuple[s.Requirement | None, list[s.DroppedStep]]:
    bad = {n: c for c, n in fails.steps}
    kept, dropped = [], []
    for x in r.rationale:
        if x.type == "inference" and x.n not in bad:
            rest = [n for n in x.from_ if n in {k.n for k in kept}]
            if not rest:
                bad[x.n] = "inference_cites_earlier_steps"
            elif rest != x.from_:
                x = x.model_copy(update={"from_": rest})
        if x.n in bad:
            dropped.append(s.DroppedStep(req_id=r.req_id, n=x.n, check=bad[x.n]))
        else:
            kept.append(x)
    update = {"rationale": kept} | ({"criticality": None} if "no_made_up_values" in fails.requirement else {})
    return (r.model_copy(update=update) if kept else None), dropped


def _order(req_id: str) -> tuple[str, int]:
    pre, num = req_id.split("-")
    return pre, int(num)


@dataclass
class Checked:
    requirements: list[s.Requirement]
    result: s.RationaleCheckResult
    dropped_topics: list[str]
    calls: int = 0


def check_round(drafts: dict[str, s.DraftOutput], intake: s.Intake, src, *, policies, redraft) -> Checked:
    """`redraft(topic_id, errors)` asks the drafter once more for a topic and returns its DraftOutput, or None."""
    ctx = Context(intake, src, policies)
    reqs, checked, rebuilt, unverified, dropped, lost = [], [], [], [], [], []
    calls = 0
    for topic_id, out in drafts.items():
        fails = {r.req_id: failures(r, ctx) for r in out.requirements}
        again = None
        if any(f.names for f in fails.values()):
            calls += 1
            errors = [f"{rid}: {c}" + (f" (step {n})" if n else "") for rid, f in fails.items()
                      for c, n in [*f.steps, *((c, None) for c in f.requirement)]]
            again = redraft(topic_id, errors)
        for r in out.requirements:
            f = fails[r.req_id]
            if f.names:
                rebuilt.append(r.req_id)
                if again and (new := next((x for x in again.requirements if x.req_id == r.req_id), None)):
                    r, f = new, failures(new, ctx)
            checked.append(s.CheckedRequirement(req_id=r.req_id, passed=not f.names, failed=f.names))
            reasons = [c + (f" (step {n})" if c in STEP_CHECKS else "") for c, n in f.steps] + f.requirement
            if f.names:
                r, gone = _keep_passing(r, f)
                dropped += gone
                if r is None:
                    lost.append(topic_id)
                    continue
            tasks = {x.source.task_id for x in r.rationale if x.type == "finding"}
            reasons += [f"{t} failed: {src.failed[t]}" for t in sorted(tasks & set(src.failed))]
            if reasons:
                unverified.append(s.Unverified(req_id=r.req_id, reasons=reasons))
            reqs.append(r)
    by_id = lambda x: _order(x.req_id)  # noqa: E731
    result = s.RationaleCheckResult(checked=sorted(checked, key=by_id), rebuilt=rebuilt, unverified=sorted(unverified, key=by_id),
                                    dropped_steps=dropped)
    return Checked(requirements=sorted(reqs, key=by_id), result=result, dropped_topics=sorted(set(lost)), calls=calls)
