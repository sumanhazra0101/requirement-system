"""Settings come from the environment or .env. A model provider's API key may be set there too, under the provider's
standard name (GROQ_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY, ...; .env is git-ignored); every other secret, and a key
not set there, comes from the macOS Keychain."""
import os
from pathlib import Path
from typing import Literal

import keyring
from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE = "reqagent"


class MissingSecret(RuntimeError):
    pass


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REQAGENT_", env_file=".env", extra="ignore")

    data_dir: Path = Path("var")
    database_url: str = "postgresql://reqagent:reqagent@localhost:5432/reqagent"
    replay: bool = False
    embeddings: Literal["ollama", "hash"] = "ollama"  # hash: a local word-hash stand-in when Ollama isn't available
    mock_model: bool = False  # true: a mock model answers every model step (no API key needed); see gateways/mock_model.py
    llm_primary: str = "gemini/gemini-3.5-flash-lite"
    llm_strong: str = "gemini/gemini-3.8-flash"
    llm_fallback: str = "groq/openai/gpt-oss-120b"
    llm_offline: str = "ollama_chat/qwen3.5:2b"
    ollama_url: str = "http://localhost:11434"
    claude_service_url: str = "http://127.0.0.1:9999/claude"  # models named claude_service/<model>
    claude_service_workdir: Path = Path("var/claude-service")  # where the service runs Claude: a folder with no CLAUDE.md
    ollama_num_ctx: int = 8192  # a local model's context; Ollama's default (4096) silently cuts a window short
    outputs_dir: Path = Path("outputs")  # where each case's outputs are saved locally (make run, and cases run in the UI)
    llm_max_tokens: int = 16000  # the answer (and thinking) per call, the same for every provider
    llm_timeout_s: int = 120  # per model call; the HTTP client's default (10 minutes) looked like a stuck case
    otlp_endpoint: str = "http://localhost:4318"
    jaeger_url: str = "http://localhost:16686"
    trace_content: Literal["off", "dataset_only"] = "off"
    fixture_web_port: int = 8765


def get_secret(name: str) -> str | None:
    """A provider's API key (`<provider>_api_key`) from the environment or .env under its standard upper-case name, else
    the Keychain; any other secret only from the Keychain. Never held by a setting, so never in a repr or a log."""
    if name.endswith("_api_key") and (value := os.environ.get(name.upper()) or dotenv_values(".env").get(name.upper())):
        return value
    return keyring.get_password(SERVICE, name)


def set_secret(name: str, value: str) -> None:
    keyring.set_password(SERVICE, name, value)
