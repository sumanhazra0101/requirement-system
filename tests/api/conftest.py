import pytest
from fastapi.testclient import TestClient

from reqagent.api.app import create_app
from tests.api import fixture_case as fx


NoJaeger = fx.Jaeger


@pytest.fixture
def system(pg):
    s = fx.system(pg)
    fx.seed(pg, s.objects)
    return s


@pytest.fixture
def app(system):
    return create_app(system, jaeger=NoJaeger())


@pytest.fixture
def client(app):
    return TestClient(app)


def sign_in(client, person_id):
    r = client.post("/api/session", json={"person_id": person_id})
    assert r.status_code == 200, r.text
    return client


@pytest.fixture
def as_(client):
    return lambda person_id: sign_in(client, person_id)
