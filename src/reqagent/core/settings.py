"""Settings that are not secret come from the environment or .env; secrets only from the macOS Keychain."""
from pathlib import Path
from typing import Literal

import keyring
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE = "reqagent"


class MissingSecret(RuntimeError):
    pass


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REQAGENT_", env_file=".env", extra="ignore")

    data_dir: Path = Path("var")
    database_url: str = "postgresql://reqagent:reqagent@localhost:5432/reqagent"
    replay: bool = False
    llm_primary: str = "gemini/gemini-3.5-flash-lite"
    llm_strong: str = "gemini/gemini-3.8-flash"
    llm_fallback: str = "groq/openai/gpt-oss-120b"
    llm_offline: str = "ollama_chat/qwen3.5:2b"
    ollama_url: str = "http://localhost:11434"
    otlp_endpoint: str = "http://localhost:4318"
    jaeger_url: str = "http://localhost:16686"
    trace_content: Literal["off", "dataset_only"] = "off"
    fixture_web_port: int = 8765


def get_secret(name: str) -> str | None:
    return keyring.get_password(SERVICE, name)


def set_secret(name: str, value: str) -> None:
    keyring.set_password(SERVICE, name, value)


def require_llm_key(settings: Settings) -> None:
    """A live run needs the primary LLM key; replay mode needs none."""
    if not settings.replay and not get_secret("gemini_api_key"):
        raise MissingSecret("gemini_api_key is not set: run `reqagent secrets set gemini_api_key`, or use --replay")
