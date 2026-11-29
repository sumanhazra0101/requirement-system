"""The Capability interface, the registry every plan step calls through, the budget meter and the task context
(multi-agent-layer-spec.md §2.4, §2.11.3, §4.1, §4.2; plan Tasks A.2, A.3).

A capability declares its call name, its input and output models, its spend kind and its binding: the permission each
of its components uses. The registry refuses to register one that doesn't. Every call goes through
`CapabilityRegistry.call`, which, in this order: finds the capability, validates the input, checks the step runner's
permission to call it and that the task lists it, charges the budget, opens a span, runs it, validates the output and
writes the step record. Any failure becomes a capability error with a reason code (§4.2), never an exception."""
import json
import re
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, ClassVar, Literal

from pydantic import BaseModel, ValidationError

from reqagent.agents.schemas import AccessGrant, SpendDecision, SpendRequest
from reqagent.capabilities.schemas import CapabilityError, CapabilityResponse
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.identity.permissions import PermissionRefused
from reqagent.observability import tracing

INTERNAL_CALLS = {"model.run", "rules.check"}  # every agent may use these; they are never listed in a task's tools


class CapabilityFailed(Exception):
    def __init__(self, reason: ReasonCode | str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason = ReasonCode(reason)
        self.detail = detail


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --- budget meter (A4) ----------------------------------------------------------------------------------------------
class BudgetMeter:
    """A4 Budget meter: counts what the task has spent against its limits and refuses what would go over."""

    def __init__(self, limits: m.Limits, usage: m.Usage | None = None, task_id: str = ""):
        self.limits = limits
        self.usage = (usage or m.Usage()).model_copy(deep=True)
        self.task_id = task_id
        self.requests: list[tuple[SpendRequest, SpendDecision]] = []

    def remaining(self) -> m.Limits:
        u = self.usage
        return m.Limits(llm_calls=self.limits.llm_calls - u.llm_calls, loops=self.limits.loops - u.loops,
                        tool_calls={t: n - u.tool_calls.get(t, 0) for t, n in self.limits.tool_calls.items()})

    def request(self, kind: str, *, tool: str | None = None, step_id: str = "", units: int = 1) -> SpendDecision:
        req = SpendRequest(task_id=self.task_id, step_id=step_id, kind=kind, tool=tool)
        left = self.remaining()
        have = {"llm_call": left.llm_calls, "loop": left.loops}.get(kind, left.tool_calls.get(tool, 0))
        allowed = units <= have
        if allowed:
            if kind == "llm_call":
                self.usage.llm_calls += units
            elif kind == "loop":
                self.usage.loops += units
            else:
                self.usage.tool_calls[tool] = self.usage.tool_calls.get(tool, 0) + units
        with tracing.span("budget_meter", task_id=self.task_id, status=None, count=units) as sp:
            if not allowed:
                sp.fail(ReasonCode.limit_reached)
        decision = SpendDecision(allowed=allowed, remaining=self.remaining())
        self.requests.append((req, decision))
        return decision

    def charge(self, kind: str, *, tool: str | None = None, step_id: str = "", units: int = 1) -> None:
        if not self.request(kind, tool=tool, step_id=step_id, units=units).allowed:
            raise CapabilityFailed(ReasonCode.limit_reached, f"{kind} {tool or ''} over the task's limits".strip())


# --- services and the task context -------------------------------------------------------------------------------------
@dataclass
class Services:
    """Everything a capability may reach, each behind its own permission check."""
    permissions: object  # identity.permissions.Permissions
    objects: object  # put(key, bytes, write_once=), get(key), exists(key), list(prefix)
    config: object  # config.loader.Configuration
    settings: dict = field(default_factory=dict)  # config/agents/capabilities/settings.yaml
    templates: dict = field(default_factory=dict)  # config/agents/templates/*.yaml, by name@version
    model: object | None = None  # complete(ModelRequest) -> ModelResponse
    tools: object | None = None  # gateways.tool_gateway.ToolGateway
    guardrails: object | None = None  # check_content(text) -> {injection, jailbreak, malicious_payload, personal_data}
    indexes: dict = field(default_factory=dict)  # "case" and "past_data": keyword(q, filters, k), vector(q, filters, k)
    policies: object | None = None  # config.loader.PolicyRegistry
    case_facts: Callable[[str], dict] | None = None  # case_id -> the four case brief fields
    record_step: Callable[..., None] = lambda **kw: None  # writes a step record (step_io)
    clock: Callable[[], datetime] = _now
    registry: "CapabilityRegistry | None" = None


KEY = re.compile(r"^case/(?P<case>[^/]+)/(?P<area>results|checkpoints|agents|snapshots|pages)/(?P<rest>.+)$")
AREA = {"results": "results", "checkpoints": "checkpoints", "agents": "checkpoints", "snapshots": "snapshots", "pages": "pages"}


@dataclass
class Ctx:
    """One agent task: its grant, its limits and the services, as every component sees them."""
    services: Services
    grant: AccessGrant
    agent_id: str
    case_id: str
    run_id: str
    task_id: str
    attempt: int
    deadline: datetime
    tools: list[str]
    budget: BudgetMeter
    evidence_ids: list[str] = field(default_factory=list)
    model_policy: str = "none"  # the case's, set by A2 from the case; until then nothing reaches a model
    classification: str = "restricted"
    step_id: str | None = None
    round: int | None = None
    last_checkpoint: m.Checkpoint | None = None
    account_id: str | None = None  # from the case facts; the tool gateway's project allow-list needs it (B2)

    @property
    def now(self) -> datetime:
        return self.services.clock()

    def require(self, action: str, resource: str, component: str, *, case_id=None, task_id=None, target=None,
                checked_by: str = "agents_layer") -> None:
        try:
            self.services.permissions.require(self.grant.grant_id, action=action, resource=resource, component=component,
                                              case_id=case_id, task_id=task_id, target=target, checked_by=checked_by)
        except PermissionRefused as e:
            raise CapabilityFailed(ReasonCode.internal_error, f"refused: {e.reason} ({component} {action} {resource})") from None

    def _scope(self, key: str, action: str) -> tuple[str, str, str | None]:
        match = KEY.match(key)
        if not match:  # anything else in the case store is reviewer feedback, read only
            case = key.split("/")[1] if key.startswith("case/") else None
            return "review_feedback", case, None
        area, rest = AREA[match["area"]], match["rest"]
        task = rest.split("/")[0].removesuffix(".json") if area in ("results", "checkpoints") else None
        if area == "results" and action == "read" and key in self.grant.readable_results:
            task = None  # a depends_on or related_to result the grant lists (D15)
        return area, match["case"], task

    def put(self, key: str, doc, component: str, *, write_once: bool = True) -> str:
        resource, case, task = self._scope(key, "write")
        self.require("write", resource, component, case_id=case, task_id=task, target=key, checked_by="object_store")
        data = (doc if isinstance(doc, (bytes, str)) else json.dumps(_jsonable(doc), sort_keys=True)).encode() \
            if not isinstance(doc, bytes) else doc
        return self.services.objects.put(key, data, write_once=write_once, content_type="application/json")

    def new_key(self, key: str) -> str:
        """The key, or key-2, key-3...: the first not written yet, so a create-only write never meets an earlier one
        (a repeated step, a repair, a retry)."""
        stem, n = key.removesuffix(".json"), 1
        while self.services.objects.exists(key):
            n += 1
            key = f"{stem}-{n}.json"
        return key

    def get(self, key: str, component: str, *, resource: str | None = None) -> dict:
        area, case, task = self._scope(key, "read")
        self.require("read", resource or area, component, case_id=case, task_id=task, target=key, checked_by="object_store")
        doc = json.loads(self.services.objects.get(key))
        if area in ("snapshots", "pages") and isinstance(doc, dict) and doc.get("task_id") not in (None, self.task_id):
            raise CapabilityFailed(ReasonCode.internal_error, f"refused: wrong_case ({key} belongs to another task, D20)")
        return doc

    def span(self, component: str, **attrs):
        return tracing.span(component, case_id=self.case_id, run_id=self.run_id, task_id=self.task_id, agent_id=self.agent_id,
                            **attrs)

    def record(self, component: str, input_, output, *, status: str = "ok", checks=None, reasoning=None) -> None:
        self.services.record_step(case_id=self.case_id, run_id=self.run_id, round_=self.round, component=component,
                                  input_=_jsonable(input_), output=_jsonable(output), checks=_jsonable(checks),
                                  reasoning=_jsonable(reasoning), status=status)

    def run_component(self, component: str, fn, input_=None, **span_attrs):
        """Run one component inside its span, and write its step record."""
        with self.span(component, **span_attrs) as sp:
            try:
                out = fn()
            except CapabilityFailed as e:
                sp.fail(e.reason)
                self.record(component, input_, {"error": e.reason, "detail": e.detail}, status="failed")
                raise
            self.record(component, input_, out)
            return out


def _jsonable(x):
    if x is None:
        return None
    if isinstance(x, BaseModel):
        return x.model_dump(mode="json", by_alias=True)
    return json.loads(json.dumps(x, default=lambda o: o.isoformat() if hasattr(o, "isoformat") else
                                 o.model_dump(mode="json") if isinstance(o, BaseModel) else str(o)))


# --- the interface ---------------------------------------------------------------------------------------------------------
class Capability(ABC):
    """One kind of work with a fixed input and output (§4.1). A subclass declares every class attribute below and
    implements run(); the registry does the rest."""
    call_name: ClassVar[str]  # e.g. "live_system.read"
    capability: ClassVar[str]  # e.g. "live_system_call", as definitions name it
    input_model: ClassVar[type[BaseModel]]
    output_model: ClassVar[type[BaseModel]]
    spend: ClassVar[Literal["llm_call", "tool_call"] | None]
    binding: ClassVar[dict[str, tuple[str, str] | None]]  # component -> (action, resource) it uses, or None (§2.11.3)

    REQUIRED = ("call_name", "capability", "input_model", "output_model", "spend", "binding")

    def units(self, inputs: BaseModel) -> int:
        """How many calls this one counts as against the tool's limit (a fetch counts each page)."""
        return 1

    @abstractmethod
    def run(self, inputs: BaseModel, ctx: Ctx) -> BaseModel | dict: ...


class CapabilityRegistry:
    def __init__(self, capabilities: list[Capability] = ()):
        self._by_call: dict[str, Capability] = {}
        for c in capabilities:
            self.register(c)

    def register(self, cap: Capability) -> None:
        missing = [a for a in Capability.REQUIRED if not hasattr(cap, a)]
        if missing:
            raise TypeError(f"{type(cap).__name__} does not declare {', '.join(missing)}")
        if not (isinstance(cap.input_model, type) and issubclass(cap.input_model, BaseModel)
                and isinstance(cap.output_model, type) and issubclass(cap.output_model, BaseModel)):
            raise TypeError(f"{type(cap).__name__}: input_model and output_model must be pydantic models")
        if not cap.binding:
            raise TypeError(f"{type(cap).__name__} has no binding: every capability names the permission each component uses")
        if cap.call_name in self._by_call:
            raise ValueError(f"call name {cap.call_name} registered twice")
        self._by_call[cap.call_name] = cap

    def get(self, call_name: str) -> Capability | None:
        return self._by_call.get(call_name)

    def capabilities(self) -> set[str]:
        return {c.capability for c in self._by_call.values()}

    def calls(self) -> dict[str, Capability]:
        return dict(self._by_call)

    def call(self, call_name: str, inputs: dict, *, ctx: Ctx, step_id: str = "") -> CapabilityResponse:
        call_id = f"call-{uuid.uuid4().hex[:8]}-{step_id}"
        start = time.perf_counter()
        before = ctx.budget.usage.model_copy(deep=True)
        cap = self._by_call.get(call_name)
        with tracing.span(call_name, case_id=ctx.case_id, task_id=ctx.task_id, agent_id=ctx.agent_id) as sp:
            try:
                if cap is None:
                    raise CapabilityFailed(ReasonCode.internal_error, f"unknown call name {call_name}")
                try:
                    parsed = cap.input_model.model_validate(inputs)
                except ValidationError as e:
                    raise CapabilityFailed(ReasonCode.internal_error, f"invalid input for {call_name}: {_first(e)}") from None
                if call_name not in INTERNAL_CALLS and call_name not in ctx.tools:
                    raise CapabilityFailed(ReasonCode.internal_error, f"{call_name} is not in the task's tools")
                ctx.require("call", f"capability:{call_name}", "step_runner")
                if cap.spend:
                    ctx.budget.charge(cap.spend, tool=call_name if cap.spend == "tool_call" else None, step_id=step_id,
                                      units=cap.units(parsed))
                out = cap.run(parsed, ctx)
                try:
                    out = cap.output_model.model_validate(out.model_dump(by_alias=True) if isinstance(out, BaseModel) else out)
                except ValidationError as e:
                    raise CapabilityFailed(ReasonCode.internal_error, f"invalid output from {call_name}: {_first(e)}") from None
                output, error = out.model_dump(mode="json", by_alias=True), None
            except CapabilityFailed as e:
                sp.fail(e.reason)
                output, error = None, CapabilityError(reason=e.reason, detail=e.detail)
        usage = _usage_diff(before, ctx.budget.usage)
        response = CapabilityResponse(call_id=call_id, status="error" if error else "ok", output=output, usage=usage,
                                      duration_ms=round((time.perf_counter() - start) * 1000, 3), error=error)
        ctx.record(call_name, inputs, response, status="failed" if error else "ok")
        return response


def _first(e: ValidationError) -> str:
    err = e.errors()[0]
    return f"{'.'.join(map(str, err['loc']))}: {err['msg']}"


def _usage_diff(before: m.Usage, after: m.Usage) -> m.Usage:
    return m.Usage(llm_calls=after.llm_calls - before.llm_calls, loops=after.loops - before.loops,
                   tool_calls={t: n - before.tool_calls.get(t, 0) for t, n in after.tool_calls.items()
                               if n - before.tool_calls.get(t, 0)})
