"""Prepare (context-layer-spec.md C3; plan Task 7.3). Rule-based. Cuts the case into windows the Brain can read:
quarantined parts and parts that may not reach a model (`local_only`, `none`) never enter a window; duplicates keep one
copy; filler is marked noise; exact patterns are tagged as signals; the rest is cut into windows per file, in the
playbook's reading order, each borrowing the last parts of the previous window of its file as context."""
import re

from reqagent.context import schemas as s

SIGNAL_TYPES = {"jira_key": "entity_id", "as_we_agreed": "past_reference", "not_in_known_terms": "unknown_term"}
NAME = re.compile(r"\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)+\b")  # runs of capitalised words, such as "Copilot Workspace"


def _norm(text: str | None) -> str:
    return " ".join(re.findall(r"\w+", (text or "").lower()))


def _unknown_terms(text: str, known: set[str]) -> list[str]:
    """Capitalised phrases in neither list of known terms. A hint only; the Brain decides."""
    out = []
    for m in NAME.finditer(text):
        words = m.group(0).split()
        if m.start() == 0 or text[:m.start()].rstrip().endswith((".", "?", "!")):
            words = words[1:]  # the first word of a sentence is capitalised anyway
        term = " ".join(words)
        t = term.lower()
        if len(words) >= 2 and not any(k in t or t in k for k in known):  # inside a known term counts as known too
            out.append(term)
    return out


def _signals(part: s.StoredPart, rules, known: set[str]) -> list[s.Signal]:
    found = []
    for rule in rules:
        if rule.id == "not_in_known_terms":
            values = _unknown_terms(part.text, known)
        elif rule.pattern:
            values = [m.group(0) for m in re.finditer(rule.pattern, part.text)]
        else:
            continue
        found += [s.Signal(part_id=part.part_id, type=SIGNAL_TYPES.get(rule.id, "entity_id"), value=v, rule=rule.id)
                  for v in dict.fromkeys(values)]
    return found


def prepare(case_id: str, parts: list[s.StoredPart], brief: s.CaseBrief, config) -> s.WindowPlan:
    settings, order = config.playbook.settings, config.playbook.reading_order
    known = {t.lower() for t in brief.known_terms.from_glossary + brief.known_terms.from_history}
    excluded, seen, keep = s.Excluded(), {}, []
    for p in parts:
        if p.quarantined:
            excluded.quarantined.append(p.part_id)
        elif p.model_policy != "external_allowed":
            continue  # stored and shown, "not analysed: local only"; the layer records them in its step record
        elif (key := _norm(p.text)) and key in seen:
            excluded.duplicates.append(s.Duplicate(part_id=p.part_id, duplicate_of=seen[key]))
        elif rule := next((r.id for r in config.signals.filler_rules if r.pattern and re.search(r.pattern, p.text or "")), None):
            excluded.noise.append(s.Noise(part_id=p.part_id, rule=rule))
        else:
            seen.setdefault(key, p.part_id)
            keep.append(p)
    signals = [sig for p in keep if p.text for sig in _signals(p, config.signals.signal_rules, known)]
    files: dict[str, list[s.StoredPart]] = {}
    for p in keep:
        files.setdefault(p.source, []).append(p)
    rank = lambda f: min(order.index(p.kind) if p.kind in order else len(order) for p in files[f])  # noqa: E731
    windows, size, overlap = [], settings.window_max_parts, settings.window_context_parts
    for f in sorted(files, key=rank):  # stable: files of the same rank keep their order of arrival
        ids = [p.part_id for p in files[f]]
        for start in range(0, len(ids), size):
            windows.append(s.Window(window_id=f"w{len(windows) + 1:02d}", file=f, part_ids=ids[start:start + size],
                                    context_part_ids=ids[max(start - overlap, 0):start] if start and overlap else None))
    return s.WindowPlan(case_id=case_id, windows=windows, window_count=len(windows), excluded=excluded, signals=signals)


def revision_plan(case_id: str, round_: int, feedback: list[s.StoredPart], context_ids: list[str]) -> s.WindowPlan:
    """A revision round (§7.2): the feedback parts are the window's own parts; the member parts of the topics in scope
    are its context. Nothing outside the scope is read."""
    own = [p.part_id for p in feedback if not p.quarantined]
    windows = [s.Window(window_id=f"r{round_}", file="review", part_ids=own, context_part_ids=context_ids or None)] if own else []
    return s.WindowPlan(case_id=case_id, windows=windows, window_count=len(windows), signals=[],
                        excluded=s.Excluded(quarantined=[p.part_id for p in feedback if p.quarantined]))
