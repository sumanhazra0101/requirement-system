import uuid

import keyring
import pytest
from cryptography.fernet import Fernet

from tests.core.test_settings import MemoryKeyring


@pytest.fixture
def ring():
    """A fake Keychain holding a vault key."""
    previous = keyring.get_keyring()
    backend = MemoryKeyring()
    backend.set_password("reqagent", "vault_key", Fernet.generate_key().decode())
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(previous)


@pytest.fixture
def case_id():
    """A case of its own for each test, so objects left in LocalStack by earlier runs never meet this one."""
    return f"RC-T-{uuid.uuid4().hex[:8]}"


@pytest.fixture
def gateway(pg, ring):
    from reqagent.ingestion.gateway import Gateway

    return Gateway(pg)


@pytest.fixture
def layer(pg, ring):
    from reqagent.ingestion.layer import IngestionLayer

    events = []
    lay = IngestionLayer(pg, emit=events.append)
    lay.events = events
    return lay
