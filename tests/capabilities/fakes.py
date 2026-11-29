"""Fakes for the capability and agent tests: an in-memory object store, step recorder, model, guardrails and
indexes, plus a factory for a task context with a real grant and the real Cedar permission check."""
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from pydantic import BaseModel

from reqagent.capabilities.base import BudgetMeter, Capability, CapabilityRegistry, Ctx, Services
from reqagent.capabilities.schemas import ModelResponse
from reqagent.config.loader import load_config, load_policies
from reqagent.core import messages as m
from reqagent.identity.grants import IdentityService
from reqagent.identity.permissions import Permissions

ROOT = Path(__file__).resolve().parents[2]
CONFIG = load_config(ROOT / "config")
POLICIES = load_policies(ROOT / "policies")
T0 = datetime(2026, 10, 15, 9, 16, 41, tzinfo=timezone.utc)
CASE = "RC-2026-0142"
FACTS = {"account_id": "crm-acc-00731", "product_area": "GenAI DLP", "region": "EMEA", "case_date": "2026-10-15",
         "classification": "internal", "model_policy": "external_allowed"}  # the case brief's four fields, and the case's own


class Clock:
    def __init__(self, at=T0):
        self.at = at

    def __call__(self):
        return self.at


class MemoryObjects:
    """The object store's interface, in memory (write-once by default, like ObjectStore)."""

    def __init__(self):
        self.data: dict[str, bytes] = {}

    def put(self, key, data, *, write_once=True, content_type=None):
        if write_once and key in self.data and self.data[key] != data:
            raise FileExistsError(key)
        self.data[key] = data
        return hashlib.sha256(data).hexdigest()

    def get(self, key):
        return self.data[key]

    def exists(self, key):
        return key in self.data

    def list(self, prefix):
        return sorted(k for k in self.data if k.startswith(prefix))

    def json(self, key):
        return json.loads(self.data[key])


@dataclass
class Recorder:
    rows: list = field(default_factory=list)

    def __call__(self, **kw):
        self.rows.append(kw)

    def components(self):
        return [r["component"] for r in self.rows]


class ScriptedModel:
    """The model gateway's interface: answers each template from a queue of raw outputs, and records every request."""

    def __init__(self, answers: dict[str, list] | None = None):
        self.answers = {k: list(v) for k, v in (answers or {}).items()}
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        from reqagent.capabilities.model_step import template_name

        queue = self.answers.get(template_name(request)) or []
        if not queue:
            raise AssertionError(f"no scripted answer left for {template_name(request)}")
        raw = queue.pop(0)
        raw = raw if isinstance(raw, str) else json.dumps(raw)
        return ModelResponse(raw_output=raw, model_ref="fake:model", tokens_in=100, tokens_out=50, latency_ms=1.0)


INJECTION = re.compile(r"ignore (all )?(previous|prior) instructions|note to the ai", re.I)


class FakeGuardrails:
    """Guardrails.check_content's interface: flags text aimed at the AI."""

    def check_content(self, text, *, names=()):
        hit = INJECTION.search(text or "")
        return {"injection": [{"rule": "ignore_instructions", "score": 0.98}] if hit else [], "jailbreak": [],
                "malicious_payload": [], "personal_data": []}


class FakeIndex:
    """CaseIndex / PastDataIndex's interface over a list of rows: keyword = shared words, vector = a fixed score."""

    def __init__(self, rows: list[dict], id_field: str, vector_scores: dict[str, float] | None = None):
        self.rows, self.id_field, self.vector_scores = rows, id_field, vector_scores or {}

    def _match(self, row, filters):
        return all(row.get(k) == v for k, v in filters.items())

    def keyword(self, query, filters, k):
        words = set(re.findall(r"\w+", query.lower()))
        scored = [(len(words & set(re.findall(r"\w+", r["text"].lower()))), r) for r in self.rows if self._match(r, filters)]
        return [r | {"score": float(s)} for s, r in sorted(scored, key=lambda x: -x[0]) if s][:k]

    def vector(self, query, filters, k):
        rows = [r | {"score": self.vector_scores[r[self.id_field]]} for r in self.rows
                if self._match(r, filters) and r[self.id_field] in self.vector_scores]
        return sorted(rows, key=lambda r: -r["score"])[:k]


ALL_ROLES = ["role:task_runner", "role:case_reader", "role:feedback_reader", "role:past_data_reader", "role:live_system_reader",
             "role:web_reader", "role:policy_reader", "role:model_user", "role:safety_check_user"]


def make_services(*, capabilities=(), model=None, tools=None, guardrails=None, indexes=None, clock=None, objects=None,
                  settings=None, templates=None, case_facts=None) -> Services:
    clock = clock or Clock()
    identity = IdentityService(signing_key=Ed25519PrivateKey.generate(), clock=clock)
    services = Services(permissions=Permissions(identity), objects=objects or MemoryObjects(), config=CONFIG,
                        settings=settings or {}, templates=templates or {}, model=model, tools=tools,
                        guardrails=guardrails or FakeGuardrails(), indexes=indexes or {}, policies=POLICIES,
                        case_facts=case_facts or (lambda case_id: FACTS), record_step=Recorder(), clock=clock)
    services.registry = CapabilityRegistry(list(capabilities))
    return services


def make_ctx(services: Services, *, agent="live_system_verifier", task="task-RC-2026-0142-live-0001", roles=ALL_ROLES,
             tools=("live_system.read", "case.search", "past_data.search", "public_sources.search", "public_sources.fetch",
                    "policy_registry.read"),
             limits=None, live_systems=("ticket_system",), evidence_ids=(), readable_results=()) -> Ctx:
    limits = limits or m.Limits(llm_calls=5, loops=2, tool_calls={t: 5 for t in tools})
    deadline = services.clock() + timedelta(minutes=5)
    grant = services.permissions.identity.issue(agent, CASE, task, roles=list(roles), definition_version="1.0.0",
                                                expires_at=deadline, live_systems=live_systems,
                                                readable_results=readable_results)
    return Ctx(services=services, grant=grant, agent_id=agent, case_id=CASE, run_id="run-RC-2026-0142-01", task_id=task,
               attempt=1, deadline=deadline, tools=list(tools), budget=BudgetMeter(limits, task_id=task),
               evidence_ids=list(evidence_ids), classification=FACTS["classification"], model_policy=FACTS["model_policy"])


# --- fake capabilities -------------------------------------------------------------------------------------------------
class EchoIn(BaseModel):
    text: str


class EchoOut(BaseModel):
    text: str
    length: int


class EchoTool(Capability):
    """A tool-type fake: counts against case.search's limit, needs the case reader role to call."""
    call_name = "case.search"
    capability = "case_search"
    input_model = EchoIn
    output_model = EchoOut
    spend = "tool_call"
    binding = {"keyword_search": ("read", "case_index")}

    def run(self, inputs, ctx):
        return {"text": inputs.text, "length": len(inputs.text)}
