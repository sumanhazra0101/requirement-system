"""Runs the orchestrator graph: one LangGraph thread per case, checkpointed in Postgres after every step."""
import threading

import psycopg
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command
from psycopg.rows import dict_row

from reqagent.core import messages as m
from reqagent.core.envelope import Envelope
from reqagent.orchestrator.graph import Deps, _key, _log, build_graph
from reqagent.stores import records as rec


class CaseBusy(RuntimeError):
    """A package arrived for a case that is still running or already finished. Superseding a review (plan O.8),
    several packages (O.11) and new versions after done or closed (O.10) are not built yet, so it is refused."""


class AlreadyDecided(RuntimeError):
    """The review was already decided; the first decision counts (architecture-overview.md §4.4)."""


class Runner:
    def __init__(self, *, layers, pool, db_url: str, config, grants=None):
        sep = "&" if "?" in db_url else "?"
        self._conn = psycopg.connect(f"{db_url}{sep}options=-csearch_path%3Dlanggraph", autocommit=True, row_factory=dict_row)
        saver = PostgresSaver(self._conn)
        saver.setup()
        self._pool = pool
        self._deps = Deps(layers=layers, pool=pool, config=config, **({"grants": grants} if grants else {}))
        self.graph = build_graph(self._deps).compile(checkpointer=saver)
        self._locks: dict = {}  # one thing at a time per case, in this process
        self._guard = threading.Lock()

    @staticmethod
    def _new_lock():
        return threading.RLock()

    def _lock(self, case_id: str):
        with self._guard:  # created once, even when two threads touch a new case at the same moment
            if case_id not in self._locks:
                self._locks[case_id] = self._new_lock()
            return self._locks[case_id]

    def close(self) -> None:
        self._conn.close()

    @staticmethod
    def _cfg(case_id: str) -> dict:
        return {"configurable": {"thread_id": case_id}}

    def state(self, case_id: str) -> dict:
        return self.graph.get_state(self._cfg(case_id)).values

    def pending(self, case_id: str) -> dict | None:
        """What the case is waiting for (a review), as IDs only; None if nothing."""
        for task in self.graph.get_state(self._cfg(case_id)).tasks:
            for itr in task.interrupts:
                return itr.value
        return None

    def _invoke(self, case_id: str, value) -> None:
        with self._lock(case_id):
            self.graph.invoke(value, self._cfg(case_id), durability="sync")

    def submit(self, envelope: Envelope) -> None:
        """Step 1: the ingestion layer reports a stored package, in its envelope. Safe to call twice at once, and
        safe for the ingestion layer to deliver the same message again after a crash."""
        event = m.PackageIngested.model_validate(envelope.body)
        with self._lock(event.case_id):
            current = self.state(event.case_id)
            seen = rec.get_event(self._pool, f"in:{event.case_id}:{envelope.message_id}")
            started = current.get("envelope", {}).get("body", {}).get("package_id") if current else None
            if seen or (current and (event.package_id in current.get("package_ids", []) or event.package_id == started)):
                if current and self.graph.get_state(self._cfg(event.case_id)).next and not self.pending(event.case_id):
                    self._invoke(event.case_id, None)  # redelivered after a crash: carry on from the checkpoint
                return  # otherwise it is a repeat: processed once (§4.4)
            if current:
                pending = self.pending(event.case_id)
                if pending and pending["kind"] == "review":  # §4.6: the package supersedes the open review
                    self.graph.invoke(Command(resume={"kind": "package", "envelope": envelope.model_dump(mode="json")}),
                                      self._cfg(event.case_id), durability="sync")
                    return
                case = rec.get_case(self._pool, event.case_id)
                if not self.graph.get_state(self._cfg(event.case_id)).next and case and case["state"] in ("done", "closed"):
                    self._invoke(event.case_id, {"envelope": envelope.model_dump(mode="json")})  # a new version
                    return
                raise CaseBusy(f"{event.case_id} is {case and case['state']}: a further package waits until it settles")
            self._invoke(event.case_id, {"case_id": event.case_id, "trace_id": envelope.trace_id,
                                         "envelope": envelope.model_dump(mode="json")})

    def resume(self, case_id: str) -> None:
        """Continue a case from its last checkpoint, for example after the process stopped."""
        snapshot = self.graph.get_state(self._cfg(case_id))
        if snapshot.values.get("status") == "failed" and not snapshot.next:
            raise NotImplementedError(f"{case_id} failed: a person resumes it with resume_failed (platform_admin)")
        with self._lock(case_id):
            pending = self.pending(case_id)
            recorded = pending and rec.get_event(self._pool, self._decision_key(case_id, pending))
            if recorded and pending["kind"] == "hold":  # a decision recorded just before the process stopped: apply it now
                self._resume_hold(case_id, recorded["envelope"]["body"])
            elif recorded:
                self._resume(case_id, recorded["envelope"]["body"])
            else:
                self._invoke(case_id, None)

    # the step before each one that can fail: resuming there sends the case into the failed step again
    BEFORE = {"context_run": "intake", "consolidate": "run_agents", "hold": "consolidate", "resume_consolidation": "hold",
              "review": "publish_draft", "revise": "review", "context_update": "review", "publish_final": None,
              "archive": "publish_final"}

    def resume_failed(self, case_id: str, *, by: str) -> None:
        """§4.3, §4.5: a person resumes a failed run or case from its checkpoint (platform_admin only). The failed step
        runs again with fresh attempts; each layer starts from its own checkpoint."""
        from reqagent.config.loader import load_people
        from reqagent.system import ROOT

        person = load_people(ROOT / "config" / "people.yaml").get(by)
        if not person or "platform_admin" not in person.roles:
            raise PermissionError(f"{by} may not resume a failed case: platform_admin only")
        with self._lock(case_id):
            snapshot = self.graph.get_state(self._cfg(case_id))
            if snapshot.values.get("status") != "failed" or snapshot.next:
                raise ValueError(f"{case_id} has not failed")
            failed_in = snapshot.values.get("failed_in")
            before = self.BEFORE.get(failed_in, "missing") if failed_in != "publish_final" else \
                ("context_update" if snapshot.values["review"]["decision"] == "approved" else "finalize")
            if before == "missing":
                raise ValueError(f"{case_id} failed in {failed_in}, which can't be resumed here")
            self.graph.update_state(self._cfg(case_id), {"status": "resuming", "resumes": snapshot.values.get("resumes", 0) + 1},
                                    as_node=before)
            self.graph.invoke(None, self._cfg(case_id), durability="sync")

    def resume_with(self, case_id: str, decision: m.ReviewDecided) -> None:
        """Step 9: accept a review decision once, the first one, from a person holding the reviewer role.
        Every decision, including one sent again after a crash, passes the same checks. The first decision is
        recorded before the graph resumes, and the graph always resumes with the recorded values; a later, different
        decision is refused. Only the decision's IDs and type go into the graph; the review service keeps the
        comments and the close reason."""
        key = _key(case_id, "review.decided", decision.review_id)
        with self._lock(case_id):
            pending = self.pending(case_id)
            if pending and pending["kind"] != "review":
                raise LookupError(f"{case_id} is waiting for {pending['kind']} {pending.get('hold_id')}, not a review")
            if pending:
                self._check(decision, pending)
            if not rec.get_event(self._pool, key):
                if not pending:
                    raise LookupError(f"no open review for {case_id}")
                _log(self._deps, self.state(case_id), key, decision)  # the log's unique key decides who was first
            first = rec.get_event(self._pool, key)["envelope"]["body"]
            for name in ("review_id", "case_id", "round", "run_id"):  # checked even once the review is over
                if str(getattr(decision, name)) != str(first[name]):
                    raise LookupError(f"decision {name} {getattr(decision, name)!r} does not match {decision.review_id}'s {first[name]!r}")
            if [str(first[k]) for k in self.SAME] != [str(getattr(decision, k)) for k in self.SAME]:
                raise AlreadyDecided(f"{decision.review_id} was already decided: {first['decision']} by {first['decided_by']}")
            if pending:
                self._resume(case_id, first)

    SAME = ("decision", "decided_by", "role", "channel", "round")  # what makes two messages the same decision

    @staticmethod
    def _decision_key(case_id: str, pending: dict) -> str:
        if pending["kind"] == "hold":
            return _key(case_id, "guardrail.decided", pending["hold_id"], pending["owner_role"])
        return _key(case_id, "review.decided", pending["review_id"])

    def resume_hold(self, case_id: str, decided: m.GuardrailReviewDecided) -> None:
        """Step 7c: the class owner decides every finding of the hold once (fix with a comment, allow with a reason).
        The first decision is recorded, without its comments and reasons, before the graph resumes; a different one is
        refused. The graph gets only the IDs and fix/allow; consolidation.resume fetches the full record (§4.10)."""
        with self._lock(case_id):
            pending = self.pending(case_id)
            open_ = pending and pending["kind"] == "hold" and decided.hold_id == pending["hold_id"] and decided.case_id == case_id
            if not open_:  # sent again once the hold is over: checked against the recorded decision
                logged = rec.get_event(self._pool, _key(case_id, "guardrail.decided", decided.hold_id, decided.role))
                if not logged or decided.case_id != case_id:
                    raise LookupError(f"no open hold {decided.hold_id} for {case_id}")
                first = logged["envelope"]["body"]
                if (first["decided_by"], sorted((x["finding_id"], x["decision"]) for x in first["decisions"])) != (
                        decided.decided_by, sorted((x.finding_id, x.decision) for x in decided.decisions)):
                    raise AlreadyDecided(f"{decided.hold_id} was already decided by {first['decided_by']}")
                return
            if decided.role != pending["owner_role"]:
                raise PermissionError(f"{decided.decided_by} decided as {decided.role}; the hold needs {pending['owner_role']}")
            ids_ = [x.finding_id for x in decided.decisions]
            if sorted(ids_) != sorted(pending["finding_ids"]) or len(set(ids_)) != len(ids_):
                raise ValueError(f"every finding of {decided.hold_id} must be decided once: {pending['finding_ids']}")
            key = self._decision_key(case_id, pending)
            if not rec.get_event(self._pool, key):
                _log(self._deps, self.state(case_id), key, decided)
            first = rec.get_event(self._pool, key)["envelope"]["body"]
            same = lambda b: (b["decided_by"], sorted((x["finding_id"], x["decision"]) for x in b["decisions"]))  # noqa: E731
            if same(first) != same(decided.model_dump(mode="json")):
                raise AlreadyDecided(f"{decided.hold_id} was already decided by {first['decided_by']}")
            self._resume_hold(case_id, first)

    def _resume_hold(self, case_id: str, first: dict) -> None:
        summary = {"hold_id": first["hold_id"], "decisions": [{"finding_id": x["finding_id"], "decision": x["decision"]}
                                                              for x in first["decisions"]]}
        self.graph.invoke(Command(resume=summary), self._cfg(case_id), durability="sync")

    def _check(self, decision: m.ReviewDecided, pending: dict) -> None:
        for name in ("review_id", "case_id", "round", "run_id"):
            if getattr(decision, name) != pending[name]:
                raise LookupError(f"decision {name} {getattr(decision, name)!r} does not match the open review's {pending[name]!r}")
        if decision.channel not in pending["channels"]:
            raise PermissionError(f"channel {decision.channel!r} is not one of this case's review channels {pending['channels']}")
        if decision.role != pending["reviewer_role"]:
            raise PermissionError(f"{decision.decided_by} decided as {decision.role}; the review needs {pending['reviewer_role']}")
        unknown = sorted({f.type for f in decision.feedback} - set(self._deps.config.feedback_types))
        if unknown:
            raise ValueError(f"feedback type {unknown[0]} is not one of {sorted(self._deps.config.feedback_types)}")
        if decision.decision not in pending["choices"]:
            raise ValueError(f"{decision.decision} is not offered in this review")
        if decision.decision == "rejected" and not decision.feedback:
            raise ValueError("a rejection needs typed feedback: the revision plan is built from it (§4.8)")

    def _resume(self, case_id: str, first: dict) -> None:
        """Resume the graph with the recorded decision's IDs and type (its comments were never logged)."""
        summary = {"review_id": first["review_id"], "round": first["round"], "decision": first["decision"],
                   "decided_by": first["decided_by"], "role": first["role"], "feedback_key": first.get("feedback_key"),
                   "feedback": [{"feedback_id": f["feedback_id"], "type": f["type"], "about": f["about"]} for f in first.get("feedback", [])]}
        self.graph.invoke(Command(resume=summary), self._cfg(case_id), durability="sync")
