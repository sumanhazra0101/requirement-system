"""The composition root: every real layer behind the orchestrator's ports, built from the settings."""
import pytest

from reqagent.core.settings import Settings
from reqagent.orchestrator import ports
from tests.conftest import TEST_DB
from tests.ingestion.conftest import ring  # noqa: F401 - a fake Keychain holding a vault key

PORTS = {"context": ports.ContextPort, "agents": ports.AgentsPort, "consolidation": ports.ConsolidationPort}


@pytest.fixture
def system(pg, ring):
    from reqagent import system as sysmod

    s = sysmod.build_system(Settings(_env_file=None, database_url=TEST_DB, mock_model=True, embeddings="hash"), pool=pg)
    yield s
    s.close()


@pytest.mark.docker
def test_every_built_layer_satisfies_its_port(system):
    for name, port in PORTS.items():
        assert isinstance(getattr(system.layers, name), port), name
    assert system.runner is not None and system.ingestion is not None


@pytest.mark.docker
def test_mock_mode_reaches_every_model_step(system):
    assert system.gateway.make_lm.__name__ == "mock_lm"


def test_first_run_creates_a_vault_key_once(ring):
    from reqagent import stack

    ring.delete_password("reqagent", "vault_key")
    assert stack.ensure_vault_key() is True and stack.ensure_vault_key() is False
