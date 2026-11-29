"""Eval harness: the normal agent shell in replay mode (multi-agent-layer-spec.md §2.12; plan Task A.4 eval gate).

Every capability call is answered from the item's recorded calls, in order per call name, and checked against what
was recorded as its input. The rule engine runs for real, and so do the model steps M1-M5, on the recorded model
answers (a live eval would call the model instead). Recorded live records and pages are stored as T7 and W7 would, so
the reply check reads them as usual. Each item runs in its own world: in-memory store, its own identity service."""
import hashlib
import json
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from reqagent.agents.schemas import RESULT_MODELS, AgentRunIn, EvalReport, GoldenItem, SuiteResult
from reqagent.capabilities.base import Capability, CapabilityFailed, CapabilityRegistry, Services
from reqagent.capabilities.catalog import capabilities
from reqagent.capabilities.model_step import template_name
from reqagent.capabilities.schemas import ModelResponse
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode
from reqagent.identity.grants import IdentityService
from reqagent.identity.permissions import Permissions

REPLAYED = {"case.search", "past_data.search", "live_system.read", "public_sources.search", "public_sources.fetch",
            "policy_registry.read", "knowledge.search"}
CASE = {"classification": "internal", "model_policy": "external_allowed"}  # the golden items' case, RC-2026-0142
AT = datetime(2026, 10, 15, 9, 16, 41, tzinfo=timezone.utc)


class MemoryObjects:
    """The object store's interface in memory, for an isolated run."""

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


def _subset(recorded, actual) -> bool:
    if isinstance(recorded, dict):
        return isinstance(actual, dict) and all(k in actual and _subset(v, actual[k]) for k, v in recorded.items())
    return recorded == actual


class Replay(Capability):
    """A capability answered from recordings, with the real capability's models, spend and binding."""

    def __init__(self, real: Capability, recorded: list[dict]):
        self.real, self.recorded = real, list(recorded)
        for attr in ("call_name", "capability", "input_model", "output_model", "spend", "binding"):
            setattr(self, attr, getattr(real, attr))

    def units(self, inputs):
        return self.real.units(inputs)

    def run(self, inputs, ctx):
        if not self.recorded:
            raise CapabilityFailed(ReasonCode.tool_unavailable, f"replay: no recorded {self.call_name} call left")
        rec = self.recorded.pop(0)
        if not _subset(rec["input"], inputs.model_dump(mode="json")):
            raise CapabilityFailed(ReasonCode.internal_error, f"replay: {self.call_name} input differs from the recording")
        out = rec["output"]
        if "error" in out:
            raise CapabilityFailed(out["error"]["reason"], out["error"]["detail"])
        if out.get("snapshot_key") and out.get("record"):  # as T7 would
            ctx.put(out["snapshot_key"], {"record": out["record"], "read_at": out.get("read_at"), "task_id": ctx.task_id},
                    "snapshot")
        for page in out.get("pages", []):  # as W7 would
            ctx.put(page["page_key"], page | {"task_id": ctx.task_id}, "page_store")
        return out


class RecordedModel:
    """The model gateway in replay: the recorded answers, by template, in order."""

    def __init__(self, answers: dict[str, list]):
        self.answers = {k: list(v) for k, v in answers.items()}

    def complete(self, req):
        queue = self.answers.get(template_name(req)) or []
        if not queue:
            raise CapabilityFailed(ReasonCode.tool_unavailable, f"replay: no recorded answer for {template_name(req)}")
        raw = queue.pop(0)
        return ModelResponse(raw_output=raw if isinstance(raw, str) else json.dumps(raw), model_ref="replay", tokens_in=0,
                             tokens_out=0, latency_ms=0)


def replay_services(item: GoldenItem, *, config, settings: dict, templates: dict, policies, extra=()) -> Services:
    calls: dict[str, list] = {}
    answers: dict[str, list] = {}
    facts: dict = dict(CASE)
    for c in item.recorded_calls:
        if c.call == "model.run":
            answers.setdefault(c.input["prompt"].split("@")[0], []).append(c.output)
        elif c.call == "case_facts":
            facts = CASE | (c.output or {})
        else:
            calls.setdefault(c.call, []).append(c.model_dump())
    clock = lambda: AT  # noqa: E731
    identity = IdentityService(signing_key=Ed25519PrivateKey.generate(), clock=clock)
    caps = []
    for cap in list(capabilities()) + list(extra):
        if cap.call_name in REPLAYED or cap.call_name in calls:
            caps.append(Replay(cap, calls.get(cap.call_name, [])))
        else:
            caps.append(cap)
    services = Services(permissions=Permissions(identity), objects=MemoryObjects(), config=config, settings=settings,
                        templates=templates, model=RecordedModel(answers), policies=policies,
                        case_facts=lambda case_id: facts, clock=clock)
    services.record_step_rows = []  # the step records of the run, for the graders and the RAG explorer
    services.record_step = lambda **kw: services.record_step_rows.append(kw)
    services.registry = CapabilityRegistry(caps)
    return services


def _minutes(iso: str) -> float:
    n = int("".join(ch for ch in iso if ch.isdigit()) or 5)
    return n / 60 if iso.endswith("S") else n * 60 if "H" in iso else n


def run_item(agent_cls, definition, item: GoldenItem, *, config, settings, templates, policies, extra=(), limits=None):
    """Run one golden item; returns (agent.completed, result document or None, services)."""
    services = replay_services(item, config=config, settings=settings, templates=templates, policies=policies, extra=extra)
    agent = agent_cls(services, definition=definition)
    d = definition
    task = item.agent_task
    deadline = AT + timedelta(minutes=_minutes(d.deadline))
    grant = services.permissions.identity.issue(d.agent_id, "RC-2026-0142", task.task_id, roles=d.roles, definition_version=d.version,
                                                expires_at=deadline, live_systems=d.live_systems)

    def n(x):
        return x if isinstance(x, int) else 10

    lim = limits or m.Limits(llm_calls=n(d.limits.llm_calls), loops=d.limits.loops,
                             tool_calls={t: n(v) for t, v in d.limits.tool_calls.items()})
    run = AgentRunIn(command="agent.run", run_id="run-RC-2026-0142-01", case_id="RC-2026-0142", task_id=task.task_id,
                     agent=d.agent_id, deadline=deadline, limits=lim, access_grant=grant.grant_id, agent_task=task)
    reply = agent.run(run)
    doc = json.loads(services.objects.get(reply.result_key)) if reply.result_key else None
    return reply, doc, services


def grade(item: GoldenItem, reply, doc) -> list[str]:
    """The code grader: what differs from the item's expected result (§2.12)."""
    exp, why = item.expected, []
    if "status" in exp and str(reply.status) != exp["status"]:
        why.append(f"status {reply.status}, expected {exp['status']}")
    if doc is None:
        return why or (["no result document"] if exp.get("status") != "failed" else [])
    if "verdicts" in exp:
        got = {v["part_id"]: v["verdict"] for v in doc.get("verdicts", [])}
        if got != exp["verdicts"]:
            why.append(f"verdicts {got}")
    if "summary_verdict" in exp and doc.get("answer", {}).get("summary_verdict") != exp["summary_verdict"]:
        why.append(f"summary_verdict {doc.get('answer', {}).get('summary_verdict')}")
    if "policy_results" in exp:
        got = {r["policy_id"]: r["result"] for r in doc.get("policy_results", [])} or \
            {f"{r['req_id']}/{r['policy_id']}": r["result"] for r in doc.get("results", [])}
        want = {k: v.lower().replace(" ", "_") for k, v in exp["policy_results"].items()}
        if {k: v for k, v in got.items() if k in want} != want:
            why.append(f"policy_results {got}")
    if "policy_flags" in exp:
        got = sorted(f"{f['req_id']}/{f['policy_id']}/{f['mark']}" for f in doc.get("policy_flags", []))
        if got != sorted(exp["policy_flags"]):
            why.append(f"policy_flags {got}")
    if "meaning" in exp and (doc.get("answer", {}).get("meaning") is None) != (exp["meaning"] is None):
        why.append("meaning")
    return why


def evaluate(agent_cls, definition, items: list[GoldenItem], **world) -> EvalReport:
    """Every item through the shell; the regression and safety suites must pass in full to release a change."""
    suites: dict[str, list[bool]] = {}
    for item in items:
        reply, doc, _ = run_item(agent_cls, definition, item, **world)
        ok = not grade(item, reply, doc) and (doc is None or RESULT_MODELS[definition.reply_schema].model_validate(doc) is not None)
        suites.setdefault("safety" if "safety" in item.tags else "regression", []).append(ok)
    results = {k: SuiteResult(items=len(v), score=sum(v) / len(v), passed=all(v)) for k, v in suites.items()}
    passed = bool(items) and all(r.passed for r in results.values())
    return EvalReport(eval_run_id=f"evr-{definition.agent_id}-{definition.version}", agent=definition.agent_id,
                      definition_version=definition.version, golden_set=definition.evals.golden_set if definition.evals else "",
                      suites=results, result="pass" if passed else "fail")
