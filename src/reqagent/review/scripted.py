"""The scripted reviewer (plan Task 11.4), for the reproducible sample run (`--review scripted`) and the end-to-end test.

`ScriptedReviewer(path, service)` replays review decisions in the shape of the master's review.decided (§4.2 step 9):
`path` is a folder of `round-<n>.json` files (dataset/reviews/<case>/) or one file (such as approve-round-1.json). Each
decision goes through ReviewService.decide as the demo user the file names, so it passes the same checks as a person's;
the scripted reviewer confirms the revision plan, as the person would on the review screen.

A live run numbers its own requirements and questions, so a scripted point names its target by meaning: `about_quote`,
a phrase from the case, is looked for in this review's open questions (for an `answer`) or in its requirements'
statements, then in the quotes they rest on (evidence and findings). Without one, the point keeps the ID it names,
which this review must have. A target that can't be found is refused, never guessed."""
import json
from pathlib import Path

QUOTED = ("evidence", "finding")  # rationale steps quoting the case or a task's source; not past decisions or policy


def _norm(text: str) -> str:
    return " ".join(str(text).split()).casefold()


class ScriptedReviewer:
    def __init__(self, path: Path | str, service):
        path = Path(path)
        files = [path] if path.is_file() else sorted(path.glob("round-*.json"))
        self.rounds = {d["round"]: d for d in (json.loads(f.read_text()) for f in files)}
        self.service = service

    def answer(self, review_id: str):
        request = self.service.session(review_id).request
        if request.round not in self.rounds:
            raise LookupError(f"no scripted decision for round {request.round}")
        d = self.rounds[request.round]
        pack = self.service.pack(review_id) if d.get("feedback") else {}
        feedback = [{"type": f["type"], "about": self._aimed(f, request, pack), "comment": f["comment"]} for f in d.get("feedback", [])]
        return self.service.decide(review_id, d["decided_by"], d["decision"], feedback, confirm_plan=True,
                                   close_reason=d.get("close_reason"), channel=d["channel"])

    def _aimed(self, f: dict, request, pack: dict) -> dict:
        about = dict(f.get("about") or {})
        if f["type"] == "add":
            return about  # something the draft doesn't have: a topic or nothing
        if f["type"] == "answer":  # an answer is about its open question, and nothing else
            return {"question_id": self._question(f, request, pack)}
        about.pop("question_id", None)
        return about | {"req_id": self._requirement(f, about.get("req_id"), pack)}

    @staticmethod
    def _question(f: dict, request, pack: dict) -> str:
        if quote := f.get("about_quote"):
            asked = {q["question_id"]: q for q in pack.get("open_questions", []) if q["question_id"] in request.open_question_ids}
            hits = [q for q, x in asked.items() if _norm(quote) in _norm(f"{x.get('question', '')} {x.get('source_quote', '')}")]
            if not hits:
                raise LookupError(f"no open question of this review mentions {quote!r}")
            return hits[0]
        wanted = (f.get("about") or {}).get("question_id")
        if wanted not in request.open_question_ids:
            raise LookupError(f"this review has no open question {wanted}; name it with about_quote")
        return wanted

    @staticmethod
    def _requirement(f: dict, wanted: str | None, pack: dict) -> str:
        reqs = pack.get("requirements", [])
        if not (quote := f.get("about_quote")):
            if wanted not in {r["req_id"] for r in reqs}:
                raise LookupError(f"this review has no requirement {wanted}; name it with about_quote")
            return wanted
        phrase, rationales = _norm(quote), pack.get("rationales", {})

        def quoted(req_id: str) -> int:
            steps = rationales.get(req_id)
            return sum(phrase in _norm((s.get("source") or {}).get("quote", "")) for s in steps if s.get("type") in QUOTED) \
                if isinstance(steps, list) else 0

        stated = [r["req_id"] for r in reqs if phrase in _norm(r["statement"])]
        cited = sorted((r["req_id"] for r in reqs if quoted(r["req_id"])), key=lambda r: -quoted(r))
        if not (stated or cited):
            raise LookupError(f"no requirement of this review states or quotes {quote!r}")
        return (stated or cited)[0]  # stated first; then the one quoting it most; ties in the pack's order
