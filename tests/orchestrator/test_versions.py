"""Master §4.11: a version is written once; a new round, an approval or a new package creates a new version."""
from reqagent.core import messages as m
from reqagent.stores import records as rec
from tests.orchestrator.driver import drive, sent


def test_approval_publishes_a_new_version(pg):
    _, layers, _ = drive(pg, "approve_round1")
    draft, approved = [r for r in sent(layers, m.PublishRequest) if r.mode in ("draft", "approved")]
    assert {d.version for d in draft.documents} == {1} and {d.version for d in approved.documents} == {2}
    assert [d.key for d in approved.documents] == [d.key for d in draft.documents]  # written from the approved draft
    assert rec.get_case(pg, "RC-2026-0142")["state"] == "done"


def test_approved_version_without_a_hash_is_invalid(pg):
    from tests.conformance.fakes import FakeLayers
    from tests.conformance.scenario import load_scenario

    layers = FakeLayers(load_scenario("approve_round1"))
    real = layers.publisher.publish
    layers.publisher.publish = lambda cmd: (lambda r: r.model_copy(update={"published": [
        p.model_copy(update={"content_sha256": None}) for p in r.published]}) if cmd.mode == "approved" else r)(real(cmd))
    drive(pg, "approve_round1", layers)
    assert rec.get_case(pg, "RC-2026-0142")["state"] == "publishing_final"
    assert {f["reason_code"] for f in rec.failures(pg, "RC-2026-0142")} == {"invalid_reply"}
