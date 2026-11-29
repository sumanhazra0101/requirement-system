import pytest

from reqagent.config.loader import load_people
from reqagent.core import messages as m
from reqagent.review.channels import Channels
from reqagent.review.service import ReviewService
from reqagent.stores.objects import ObjectStore
from tests.conformance import contract
from tests.orchestrator.driver import CONFIG
from tests.publishing import docs

PEOPLE = load_people(docs.fx.ROOT / "config" / "people.yaml")


def review_request(round_: int = 1, **changes) -> m.ReviewRequest:
    """The master's review.request (§4.2 step 8), sent through the case's channels from configuration."""
    cmd = contract.sample_commands(docs.CASE)[("review_channel", "post_review")]
    return cmd.model_copy(update={"channels": [m.Channel(**c) for c in CONFIG.channels["review"]], "round": round_,
                                  "review_id": f"rev-{docs.CASE}-r{round_}"} | changes)


@pytest.fixture
def objects(pg):
    return ObjectStore(pg)


@pytest.fixture
def channels(pg, tmp_path):
    return Channels(pg, outbox=tmp_path / "outbox")


@pytest.fixture
def decided():
    return []


@pytest.fixture
def service(pg, objects, channels, decided):
    docs.seed_pack(objects, 1)
    return ReviewService(pg, objects, people=PEOPLE, channels=channels, on_decision=decided.append)
