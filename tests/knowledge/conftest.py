import pytest

from reqagent.identity import grants
from reqagent.identity.permissions import CEDAR
from reqagent.knowledge import permissions as kp
from tests.ingestion.conftest import ring  # noqa: F401 - the fake Keychain with a vault key, for Guardrails' token vault


@pytest.fixture
def cedar(tmp_path, monkeypatch):
    """The agent policies with the knowledge reader role, which the identity layer has yet to add."""
    monkeypatch.setitem(grants.ROLE_PERMISSIONS, kp.ROLE, kp.ROLE_PERMISSIONS)
    (tmp_path / "agents.cedar").write_text((CEDAR / "agents.cedar").read_text() + kp.CEDAR)
    (tmp_path / "people.cedar").write_text((CEDAR / "people.cedar").read_text())
    return tmp_path
