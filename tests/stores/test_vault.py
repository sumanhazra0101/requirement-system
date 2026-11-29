"""Token vault: personal data kept encrypted, replaced elsewhere by tokens (plan Task 3.7)."""
import keyring
import pytest
from cryptography.fernet import Fernet

from reqagent.core.settings import MissingSecret
from reqagent.stores.vault import Vault
from tests.core.test_settings import MemoryKeyring


@pytest.fixture
def ring():
    previous = keyring.get_keyring()
    backend = MemoryKeyring()
    backend.set_password("reqagent", "vault_key", Fernet.generate_key().decode())
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(previous)


@pytest.fixture
def vault(pg, ring):
    return Vault(pg)


def test_value_not_stored_in_clear(vault, pg):
    token = vault.put("priya.n@globex.example", "email", case_id="RC-2026-0142", classification="internal")
    assert token.startswith("<EMAIL:e_") and token.endswith(">")
    with pg.connection() as conn:
        rows = conn.execute("SELECT * FROM app.vault_tokens").fetchall()
    assert len(rows) == 1 and b"priya" not in b"".join(str(c).encode() for c in rows[0])


def test_same_value_same_token_per_case(vault, pg):
    a = vault.put("priya.n@globex.example", "email", case_id="RC-2026-0142", classification="internal")
    b = vault.put("Priya.N@globex.example ", "email", case_id="RC-2026-0142", classification="internal")
    c = vault.put("priya.n@globex.example", "email", case_id="RC-2026-0099", classification="internal")
    assert a == b == c  # the spec: the same value gets the same token within a tenant, so across cases too
    assert vault.put("daniel@northwind.example", "email", case_id="RC-2026-0142", classification="internal") != a
    with pg.connection() as conn:
        assert conn.execute("SELECT count(*) FROM app.vault_tokens").fetchone()[0] == 3  # one row per token and case


def test_resolve_denied_for_agent(vault):
    token = vault.put("+44 20 7946 0958", "phone", case_id="RC-2026-0142", classification="internal")
    assert vault.resolve(token, "u-priv-1") == "+44 20 7946 0958"  # privacy_owner
    assert vault.resolve(token, "svc:ingestion") == "+44 20 7946 0958"
    for actor in ("agent:precedent", "u-rev-1", "u-admin-1", "svc:context"):
        with pytest.raises(PermissionError):
            vault.resolve(token, actor)
    with pytest.raises(KeyError):
        vault.resolve("<EMAIL:e_000000>", "svc:ingestion")


def test_participant_id_comes_from_the_person_token(vault):
    token = vault.put("Priya Nair", "person", case_id="RC-2026-0142", classification="internal")
    assert vault.participant_id("Priya Nair") == "pt_" + token[len("<PERSON:p_"):-1]
    assert vault.participant_id("priya  nair") == vault.participant_id("Priya Nair")


def test_missing_key_refused(pg):
    previous = keyring.get_keyring()
    keyring.set_keyring(MemoryKeyring())
    try:
        with pytest.raises(MissingSecret):
            Vault(pg)
    finally:
        keyring.set_keyring(previous)
