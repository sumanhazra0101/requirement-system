import keyring
import pytest
from keyring.backend import KeyringBackend

from reqagent.core.settings import Settings, get_secret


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
def ring(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # no .env here: a developer's real key must not leak into the test
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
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


def test_secret_never_in_repr(ring):
    ring.set_password("reqagent", "gemini_api_key", "k-123")
    s = Settings(_env_file=None)
    assert "k-123" not in repr(s) and "k-123" not in s.model_dump_json()

    secret_like = [f for f in Settings.model_fields if any(w in f for w in ("key", "secret", "password"))]
    assert secret_like == []  # API keys are read by get_secret, never held by a setting


def test_env_example_lists_every_setting():
    from pathlib import Path

    text = (Path(__file__).resolve().parents[2] / ".env.example").read_text()
    for name in Settings.model_fields:
        documented = f"{name.upper()}=" if name.endswith("_api_key") else f"REQAGENT_{name.upper()}="  # keys by their usual names
        assert documented in text, documented


def test_llm_keys_come_from_env_first_then_the_keychain(monkeypatch, tmp_path):
    """GEMINI_API_KEY and GROQ_API_KEY may be set in .env (git-ignored) or the environment; else the Keychain."""
    import keyring

    from reqagent.core import settings as st

    backend = MemoryKeyring()
    backend.set_password(st.SERVICE, "groq_api_key", "from-keychain")
    previous = keyring.get_keyring()
    keyring.set_keyring(backend)
    try:
        env = tmp_path / ".env"
        env.write_text("GEMINI_API_KEY=from-dotenv\n")
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
        assert st.get_secret("gemini_api_key") == "from-dotenv"
        assert st.get_secret("groq_api_key") == "from-keychain"
        monkeypatch.setenv("GROQ_API_KEY", "from-env")
        assert st.get_secret("groq_api_key") == "from-env"
        assert "from-dotenv" not in repr(st.Settings())  # never shown in logs or errors
        env.write_text("MISTRAL_API_KEY=any-provider\n")  # any provider's key, by its standard name
        assert st.get_secret("mistral_api_key") == "any-provider"
    finally:
        keyring.set_keyring(previous)
