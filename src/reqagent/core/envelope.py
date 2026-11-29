"""The message envelope every message uses (architecture-overview.md §3) and the base models."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    """Base for every schema: unknown fields are an error."""

    model_config = ConfigDict(extra="forbid")


class Envelope(Strict):
    model_config = ConfigDict(extra="forbid", validate_by_name=True, serialize_by_alias=True)

    schema_: str = Field(alias="schema")  # e.g. "reqagent.orch.context_run/1.0"; names the body's schema
    message_id: str
    trace_id: str  # one per case, set by the Gateway
    package_id: str | None = None
    case_id: str
    produced_by: str
    produced_at: datetime
    body: dict


class Command(Strict):
    """Every command carries its attempt and a deadline (§4.4). A spec example that omits attempt means attempt 1."""

    attempt: int = 1
    deadline: datetime | None = None  # the orchestrator always sets it; some spec examples omit it
