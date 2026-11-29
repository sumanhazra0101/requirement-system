"""Stitch S5 (plan Task 11.5): the real Publisher, case archive and review service replace their fakes behind the real
orchestrator. Context, agents and consolidation are still fakes; the consolidation fake also leaves real BRD and ERD files
(and the review pack) in the case store, built by the consolidation layer's own document builder, so the Publisher has
real files and hashes to check. Reviews are decided by the scripted reviewer through ReviewService.decide, which hands each
decision to Runner.resume_with. The orchestrator must do exactly what it does with the fakes
(architecture-overview.md §3 steps 7e-7f, 8-9, 11a-11b, 15a-15b, 16-17; §4.8, §4.9, §4.11)."""
import json
from pathlib import Path

import pytest

from reqagent.core import ids
from reqagent.core import messages as m
from reqagent.orchestrator import ports
from reqagent.publishing.archive import Archive
from reqagent.publishing.publisher import Publisher
from reqagent.publishing.repository import Repository
from reqagent.publishing.schemas import ArchiveManifest
from reqagent.review.channels import Channels
from reqagent.review.holds import HoldService
from reqagent.review.scripted import ScriptedReviewer
from reqagent.review.service import ReviewService
from reqagent.stores import records as rec
from reqagent.stores.objects import ObjectStore
from tests.conformance import contract
from tests.conformance.fakes import FakeConsolidation, FakeLayers
from tests.conformance.scenario import load_scenario
from tests.conftest import clean
from tests.orchestrator import driver
from tests.publishing import docs
from tests.review.conftest import PEOPLE

pytestmark = [pytest.mark.docker, pytest.mark.spec("architecture-overview.md §3 steps 7e-7f, 8-9, 11a-11b, 15a-15b, 16-17; §4.9, §4.11")]
CASE = docs.CASE
APPROVE = Path(__file__).parents[1] / "review" / "reviews" / CASE / "approve-round-1.json"
CLOSE_REASON = "Customer paused the project."
OWNER = {"privacy_owner": "u-priv-1", "security_owner": "u-sec-1"}  # demo users holding each class owner role


class Recorded:
    """A real component, with every command it receives recorded like the fakes record theirs."""

    def __init__(self, real, layers):
        self.real, self.layers = real, layers

    def __getattr__(self, name):
        method = getattr(self.real, name)

        def call(*args):
            if args and hasattr(args[0], "command"):
                self.layers.received.append(args[0])
            return method(*args)
        return call


class SeededConsolidation(FakeConsolidation):
    """The consolidation fake, leaving real documents in the case store and naming their real hashes."""

    def __init__(self, layers, objects):
        super().__init__(layers)
        self.objects = objects

    def _completed(self, case_id, run_id, version, final=False):
        done = super()._completed(case_id, run_id, version, final)
        docs.seed_pack(self.objects, version)
        return done.model_copy(update={"outputs": docs.seed(self.objects, version, "closed_not_approved" if final else "draft")})


class S5:
    def __init__(self, pg, scenario, outbox):
        self.layers = FakeLayers(load_scenario(scenario) if isinstance(scenario, str) else scenario)
        self.objects = ObjectStore(pg)
        self.runner = None
        self.channels = Channels(pg, outbox=outbox)
        self.service = ReviewService(pg, self.objects, people=PEOPLE, channels=self.channels,
                                     on_decision=lambda d: self.runner.resume_with(d.case_id, d), config=driver.CONFIG,
                                     provenance=lambda case_id, key: self.layers.consolidation.provenance(case_id, key),
                                     case_tasks=lambda case_id: {k: t["agent"] for k, t in self.runner.state(case_id)["tasks"].items()})
        self.holds = HoldService(pg, self.objects, people=PEOPLE, channels=self.channels,
                                 on_hold_decision=lambda d: self.runner.resume_hold(d.case_id, d))
        self.publisher, self.archive = Publisher(pg, self.objects), Archive(pg, self.objects)
        self.layers.consolidation = SeededConsolidation(self.layers, self.objects)
        self.layers.publisher = Recorded(self.publisher, self.layers)
        self.layers.archive = Recorded(self.archive, self.layers)
        self.layers.review_channel = Recorded(self.service, self.layers)
        self.layers.guardrail_owner = Recorded(self.holds, self.layers)

    def drive(self, pg, reviews: Path):
        sc, _, self.runner = driver.start(pg, self.layers.scenario, self.layers)
        reviewer = ScriptedReviewer(reviews, self.service)
        self.runner.submit(driver.package_event(sc, sc.packages[0]))
        while pending := self.runner.pending(sc.case_id):
            if pending["kind"] == "hold":  # the class owner decides on the hold screen, as the scenario scripts it
                n = int(pending["hold_id"].rsplit("-", 1)[1])
                self.holds.decide_hold(pending["hold_id"], OWNER[pending["owner_role"]],
                                       sc.rounds[pending["round"] - 1].hold_decisions[n - 1])
            else:
                reviewer.answer(pending["review_id"])
        return self


def flow(pool, layers, runner) -> dict:
    events = [e["type"] for e in rec.events_since(pool, CASE, 0)]
    return {"commands": sorted(type(c).__name__ for c in layers.received),
            "case": rec.transitions(pool, CASE), "run": rec.transitions(pool, ids.run_id(CASE, 1)),
            "events": sorted(events),  # the agents run in parallel; from consolidation on, the order is fixed:
            "from_consolidation": events[events.index("consolidation.run"):],
            "tasks": sorted((t["task_id"], t["state"], tuple(t["depends_on"])) for t in rec.tasks_for_case(pool, CASE)),
            "case_state": rec.get_case(pool, CASE)["state"], "pending": runner.pending(CASE)}


def _closed():
    sc = load_scenario("approve_round1")
    return sc.model_copy(update={"rounds": [sc.rounds[0].model_copy(update={"review": sc.rounds[0].review.model_copy(
        update={"decision": "closed", "close_reason": CLOSE_REASON})})]})


def _close_file(tmp_path) -> Path:
    path = tmp_path / "round-1.json"
    path.write_text(json.dumps(json.loads(APPROVE.read_text()) | {"decision": "closed", "close_reason": CLOSE_REASON}))
    return path


def test_port_contract_on_real_s5(pg, tmp_path):
    """The same contract checks as O.2 on the real Publisher, review service and archive; then each command in the order a
    case meets them must succeed, not just reply."""
    s5 = S5(pg, "approve_round1", tmp_path)
    for name, real in (("publisher", s5.publisher), ("review_channel", s5.service), ("archive", s5.archive),
                       ("guardrail_owner", s5.holds)):
        assert isinstance(real, ports.PORTS[name]), name
    contract.check_all(s5.layers, case_id=CASE, trace_id="tr-4f1c2a9e")
    clean(pg)
    s5 = S5(pg, "approve_round1", tmp_path)
    outputs = docs.seed(s5.objects, 1)
    draft = s5.layers.publisher.publish(docs.request(outputs))
    assert type(draft) is m.PublishCompleted and draft.failed == []
    assert [(p.version, p.status, p.content_sha256) for p in draft.published] == [(1, "draft", o.content_sha256) for o in outputs]
    cmd = contract.sample_commands(CASE)[("review_channel", "post_review")].model_copy(update={"published": draft.published})
    docs.seed_pack(s5.objects, 1)
    s5.layers.review_channel.post_review(cmd)
    s5.runner = type("Runner", (), {"resume_with": lambda self, case_id, d: None})()
    decided = s5.service.decide(cmd.review_id, "u-rev-1", "approved", channel="slack")
    assert s5.layers.review_channel.decision(CASE, cmd.review_id) == decided
    approved = s5.layers.publisher.publish(docs.request(outputs, "approved"))
    assert [(p.version, p.status) for p in approved.published] == [(2, "approved")] * 2 and approved.failed == []
    assert all(a.content_sha256 != d.content_sha256 for a, d in zip(approved.published, draft.published))
    written = s5.layers.archive.write(contract.sample_commands(CASE)[("archive", "write")].model_copy(update={"final_status": "done"}))
    assert (written.case_id, written.final_status, written.archive_key) == (CASE, "done", ids.archive_key(CASE))


def test_g1_still_passes_with_real_s5(pg, tmp_path):
    """The same flow as with the fakes: commands, state transitions, events and tasks."""
    _, fake_layers, fake_runner = driver.drive(pg, "approve_round1")
    fake = flow(pg, fake_layers, fake_runner)
    clean(pg)
    s5 = S5(pg, "approve_round1", tmp_path).drive(pg, APPROVE)
    real = flow(pg, s5.layers, s5.runner)
    assert real == fake and real["case_state"] == "done" and real["pending"] is None


def test_three_versions_and_archive_on_real_publisher(pg, tmp_path):
    """Arrows 15-16 (draft), 25-26 (approved), 31-32 (closed) and the archive: round 1's draft is v1, the approval is v2
    with a hash of its own, a closed case's final version keeps its file's hash; each case is archived once."""
    s5 = S5(pg, "approve_round1", tmp_path).drive(pg, APPROVE)
    draft, approved = driver.sent(s5.layers, m.PublishRequest)
    assert (draft.mode, approved.mode, [d.version for d in approved.documents]) == ("draft", "approved", [2, 2])
    for kind in ("brd", "erd"):
        record = Repository(pg).record(ids.doc_id(kind, CASE))
        assert [(v.version, v.status, v.was) for v in record.versions] == [(1, "superseded", "draft"), (2, "approved", None)]
        assert record.current == 2 and record.versions[0].content_sha256 != record.versions[1].content_sha256
    review = driver.sent(s5.layers, m.ReviewRequest)[0]
    assert [p.url for p in review.published] == [f"docrepo://{CASE}/brd/v1", f"docrepo://{CASE}/erd/v1"]
    [archive] = driver.sent(s5.layers, m.ArchiveWrite)
    manifest = ArchiveManifest.model_validate_json(s5.objects.get(ids.archive_key(CASE) + "manifest.json"))
    assert manifest.final_status == "done" and {d.current for d in manifest.documents} == {2}
    assert [o.content_sha256 for o in manifest.final_outputs] == [d.versions[1].content_sha256 for d in manifest.documents]
    assert f"case/{CASE}/reviews/rev-{CASE}-r1.json" in {f.source for f in manifest.files["reviews"]}

    clean(pg)
    s5 = S5(pg, _closed(), tmp_path).drive(pg, _close_file(tmp_path))
    closed = [r for r in driver.sent(s5.layers, m.PublishRequest) if r.mode == "closed"][0]
    for d in closed.documents:
        record = Repository(pg).record(d.doc_id)
        assert [(v.version, v.status) for v in record.versions] == [(1, "superseded"), (2, "closed_not_approved")]
        assert record.versions[1].content_sha256 == d.content_sha256 and record.current == 2
    assert rec.get_case(pg, CASE)["state"] == "closed"
    assert ArchiveManifest.model_validate_json(s5.objects.get(ids.archive_key(CASE) + "manifest.json")).final_status == "closed"


def test_scripted_reviewer_drives_rounds(pg, tmp_path):
    """Arrows 17-19 through the real review service: the request reaches the inbox and the outbox as links, the scripted
    decision resumes the graph, and a closing decision's reason is fetched from the service for consolidation.finalize."""
    s5 = S5(pg, "approve_round1", tmp_path).drive(pg, APPROVE)
    review_id = f"rev-{CASE}-r1"
    decided = s5.service.decision(CASE, review_id)
    assert (decided.decision, decided.decided_by, decided.channel) == ("approved", "u-rev-1", "inbox")
    assert [i.kind for i in s5.channels.inbox(["role:requirement_owner"])] == ["review_request"]
    # the request by email and Slack, its closing on both, and the approval posted to Slack (links only)
    assert sorted(p.suffix for p in tmp_path.iterdir() if p.suffix in (".eml", ".json")) == [".eml", ".eml", ".json", ".json", ".json"]
    assert len(list(tmp_path.glob("*-approved-slack.json"))) == 1
    assert s5.runner.pending(CASE) is None and rec.get_case(pg, CASE)["state"] == "done"

    clean(pg)
    s5 = S5(pg, _closed(), tmp_path / "closed").drive(pg, _close_file(tmp_path))
    [finalize] = driver.sent(s5.layers, m.ConsolidationFinalize)
    assert (finalize.reason, finalize.closed_by.person_id, finalize.closed_by.role) == (CLOSE_REASON, "u-rev-1", "requirement_owner")


def test_hold_decided_on_the_real_owner_service(pg, tmp_path):
    """Arrows 11-13 through the real hold service: the request reaches the privacy owner's inbox as a link, the owner's
    decision resumes the graph, and consolidation.resume carries the comment fetched from the service, which the
    orchestrator never keeps. The case then runs to the end as with the fakes."""
    _, fake_layers, fake_runner = driver.drive(pg, "hold_round1")
    fake = flow(pg, fake_layers, fake_runner)
    clean(pg)
    s5 = S5(pg, "hold_round1", tmp_path).drive(pg, APPROVE)
    assert flow(pg, s5.layers, s5.runner) == fake and rec.get_case(pg, CASE)["state"] == "done"
    hold_id = f"hold-{CASE}-r1-01"
    [item] = s5.channels.inbox(["role:privacy_owner"])
    assert (item.kind, item.ref_id, item.links) == ("hold", hold_id, [f"/holds/{hold_id}"])
    [resume] = driver.sent(s5.layers, m.ConsolidationResume)
    comment = "Use the person's token, not the address."
    assert [(d.finding_id, d.decision, d.comment) for d in resume.decisions] == [("gr-r1-01", "fix", comment)]
    assert s5.holds.decision(CASE, hold_id).decided_by == "u-priv-1"
    with pg.connection() as conn:
        assert comment not in str(conn.execute("SELECT envelope FROM app.events").fetchall())
    manifest = ArchiveManifest.model_validate_json(s5.objects.get(ids.archive_key(CASE) + "manifest.json"))
    assert f"case/{CASE}/reviews/{hold_id}-privacy_owner.json" in {f.source for f in manifest.files["reviews"]}


def test_hold_refused_to_someone_without_the_owner_role(pg, tmp_path):
    s5 = S5(pg, "hold_round1", tmp_path)
    sc, _, s5.runner = driver.start(pg, s5.layers.scenario, s5.layers)
    s5.runner.submit(driver.package_event(sc, sc.packages[0]))
    pending = s5.runner.pending(CASE)
    for person in ("u-rev-1", "u-sec-1"):
        with pytest.raises(PermissionError):
            s5.holds.decide_hold(pending["hold_id"], person, sc.rounds[0].hold_decisions[0])
    assert s5.runner.pending(CASE) == pending and rec.get_case(pg, CASE)["state"] == "held"


def test_plan_preview_equals_executed_plan(pg, tmp_path):
    """M15: the plan the reviewer is shown before rejecting is the plan the orchestrator then posts and runs."""
    s5 = S5(pg, "revise_three_rounds", tmp_path)
    sc, _, s5.runner = driver.start(pg, s5.layers.scenario, s5.layers)
    s5.runner.submit(driver.package_event(sc, sc.packages[0]))
    review_id = s5.runner.pending(CASE)["review_id"]
    reviews = Path(__file__).parents[1] / "review" / "reviews" / CASE
    feedback = [{k: f[k] for k in ("type", "about", "comment")} for f in json.loads((reviews / "round-1.json").read_text())["feedback"]]
    preview = s5.service.preview_plan(review_id, feedback)
    assert driver.sent(s5.layers, m.RevisionPlan) == []  # shown, not run
    ScriptedReviewer(reviews, s5.service).answer(review_id)
    [posted] = driver.sent(s5.layers, m.RevisionPlan)
    assert preview.model_dump(exclude={"deadline", "attempt"}) == posted.model_dump(exclude={"deadline", "attempt"})
    assert [a.action for a in posted.actions] == ["rerun_task", "consolidate_only"]
