import keyring
import pytest
from keyring.backend import KeyringBackend

from reqagent.core.settings import MissingSecret, Settings, get_secret, require_llm_key


class MemoryKeyring(KeyringBackend):
    priority = 1

    def __init__(self):
        self.store = {}

    def get_password(self, service, username):
        return self.store.get((service, username))

    def set_password(self, service, username, password):
        self.store[(service, username)] = password

    def delete_password(self, service, username):
        self.store.pop((service, username), None)


@pytest.fixture
def ring():
    previous = keyring.get_keyring()
    backend = MemoryKeyring()
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(previous)


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("REQAGENT_REPLAY", "true")
    monkeypatch.setenv("REQAGENT_JAEGER_URL", "http://jaeger:16686")
    s = Settings(_env_file=None)
    assert s.replay is True
    assert s.jaeger_url == "http://jaeger:16686"
    assert s.trace_content == "off"


def test_secret_read_from_keyring(ring):
    ring.set_password("reqagent", "gemini_api_key", "k-123")
    assert get_secret("gemini_api_key") == "k-123"


def test_missing_llm_key_fails_unless_replay(ring):
    with pytest.raises(MissingSecret):
        require_llm_key(Settings(_env_file=None, replay=False))
    require_llm_key(Settings(_env_file=None, replay=True))  # replay needs no key


def test_secret_never_in_repr(ring):
    ring.set_password("reqagent", "gemini_api_key", "k-123")
    s = Settings(_env_file=None)
    require_llm_key(s)
    assert "k-123" not in repr(s) and "k-123" not in s.model_dump_json()
    assert not any(w in f for f in Settings.model_fields for w in ("key", "secret", "password"))


def test_env_example_lists_every_setting():
    from pathlib import Path

    text = (Path(__file__).resolve().parents[2] / ".env.example").read_text()
    for name in Settings.model_fields:
        assert f"REQAGENT_{name.upper()}=" in text
