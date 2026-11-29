"""The multi-agent layer behind the orchestrator's AgentsPort: run(agent.run) -> agent.completed (plan Tasks A.5, 9.7).

It finds the agent's class and its active definition (in the registry, or the four built-in agents), and runs it under
the agent's own identity with the grant the orchestrator passed. `grants` is what the orchestrator calls before it sends
a task: the identity service issues a grant for the agent, case and task, expiring at the task's deadline (§2.10).
`build_services` wires the shared services: the object store, Postgres step records, the identity service, both search
indexes, the tool gateway (MCP ticket system and the allow-listed web), the Guardrails Service and the model."""
from datetime import date, datetime, timedelta, timezone

from reqagent.agents.definitions import load_definition, load_settings, load_templates
from reqagent.agents.live_verifier import LiveSystemVerifierAgent
from reqagent.agents.policy import PolicyAgent
from reqagent.agents.precedent import PrecedentAgent
from reqagent.agents.research import ExternalResearchAgent
from reqagent.capabilities.base import Services
from reqagent.capabilities.catalog import registry
from reqagent.core import messages as m
from reqagent.core.enums import ReasonCode

BUILT_IN = {"precedent": PrecedentAgent, "live_system_verifier": LiveSystemVerifierAgent,
            "external_research": ExternalResearchAgent, "policy": PolicyAgent}


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AgentsLayer:
    def __init__(self, services: Services, *, registry_service=None, agents: dict | None = None, is_paused=None):
        self.services = services
        self.registry_service = registry_service
        self.agents = agents if agents is not None else {a: (cls, load_definition(a)) for a, cls in BUILT_IN.items()}
        self.is_paused = is_paused or (registry_service.store.is_paused if registry_service else (lambda agent_id: False))

    def _entry(self, agent_id: str):
        if self.registry_service is not None:
            return self.registry_service.active(agent_id)
        return self.agents.get(agent_id)

    def run(self, cmd: m.AgentRun) -> m.AgentCompleted:
        entry = self._entry(cmd.agent)
        if entry is None:
            return m.AgentCompleted(event="agent.completed", run_id=cmd.run_id, case_id=cmd.case_id, task_id=cmd.task_id,
                                    agent=cmd.agent, status=m.TaskState.failed, reason=ReasonCode.internal_error,
                                    usage=m.Usage(), finished_at=self.services.clock())
        cls, definition = entry
        return cls(self.services, definition=definition, is_paused=self.is_paused).run(cmd)

    def grants(self, case_id: str, task_id: str, agent_id: str) -> str:
        """For the orchestrator (Runner(grants=...)): a fresh grant for each attempt, expiring at the task's deadline."""
        entry = self._entry(agent_id)
        if entry is None:
            return "grt-none"
        _, d = entry
        minutes = self.services.config.limits.task.deadline_minutes.get(agent_id, 5)
        return self.services.permissions.identity.issue(
            agent_id, case_id, task_id, roles=d.roles, definition_version=d.version, live_systems=d.live_systems,
            expires_at=self.services.clock() + timedelta(minutes=minutes)).grant_id


class CaseFacts:
    """The four case brief fields agents get (§2.2), from the context layer's case memory. The brief has no case date,
    so it is the date of the case's first package (pkg-YYYY-MM-DD-NNNN). Also the case's classification and model policy,
    which the shell keeps on the task context and never puts in the working context: a restricted case, or one case
    memory doesn't know, is `model_policy: none` (GAP-025)."""

    def __init__(self, case_memory):
        self.case_memory = case_memory

    def __call__(self, case_id: str) -> dict:
        brief, case = self.case_memory.get_brief(case_id), self.case_memory.get_case(case_id)
        account = getattr(brief, "account", None)
        day = None
        if case is not None and case.created_from.startswith("pkg-"):
            day = date.fromisoformat(case.created_from[4:14]).isoformat()
        classification = getattr(case, "classification", None) or "restricted"
        return {"account_id": getattr(account, "account_id", None), "region": getattr(account, "region", None),
                "product_area": getattr(brief, "product_area", None), "case_date": day, "classification": classification,
                "model_policy": "none" if classification == "restricted" else "external_allowed"}


def build_services(pool, config, *, policies, model=None, guardrails=None, indexes=None, case_facts=None, web=None,
                   identity=None, objects=None, clock=_now, audit=None) -> Services:
    """The services the layer runs with. Anything not given is the shared one. `audit` takes every permission decision
    (stores.agent_audit.AgentAudit(pool) keeps them in Postgres); without it they are dropped."""
    from reqagent.gateways.tool_gateway import ToolGateway
    from reqagent.identity.grants import IdentityService
    from reqagent.identity.permissions import Permissions
    from reqagent.stores import records
    from reqagent.stores.objects import ObjectStore

    identity = identity or IdentityService(pool, clock=clock)
    permissions = Permissions(identity, audit=audit)
    settings = load_settings()
    th = config.limits.thresholds
    tools = ToolGateway(permissions=permissions, connectors=config.connectors, pins=settings.get("tool_pins", {}),
                        timeout_s=config.limits.tool.timeout_seconds, retries=config.limits.tool.retries,
                        backoff=th.backoff_seconds, calls_per_second=th.calls_per_second_per_system,
                        allowed_domains=config.allow_lists.get("web_domains", []), web=web)
    if indexes is None or case_facts is None or guardrails is None:
        from reqagent.capabilities.retrieval import PastIndex
        from reqagent.knowledge.collections import load_collections
        from reqagent.knowledge.store import KnowledgeIndex
        from reqagent.stores.case_memory import CaseMemory
        from reqagent.stores.embeddings import embedder as configured_embedder
        from reqagent.stores.indexes import CaseIndex, PastDataIndex
        from reqagent.stores.past_data import PastData

        embedder = configured_embedder()  # Ollama, or the hash stand-in (REQAGENT_EMBEDDINGS), as for the rest of the system
        memory = CaseMemory(pool, embedder)

        def classification_of(case_id):  # a past record's case, for the caller's classification (R.2)
            return getattr(memory.get_case(case_id), "classification", None)

        from reqagent.knowledge.embed import configured as knowledge_embedder
        indexes = indexes or {"case": CaseIndex(pool, embedder),
                              "past_data": PastIndex(PastDataIndex(pool, embedder), PastData(pool, embedder), classification_of),
                              "knowledge": KnowledgeIndex(pool, knowledge_embedder(), load_collections())}
        case_facts = case_facts or CaseFacts(memory)
        if guardrails is None:
            from reqagent.guardrails.service import Guardrails
            guardrails = Guardrails(None, config=config)
    if model is None:  # the shared model gateway: providers, fallback, recordings and replay
        from reqagent.gateways.model_gateway import ModelGateway
        model = ModelGateway(config.models)

    def record_step(**kw):
        records.record_step(pool, kw["case_id"], kw["run_id"], kw["round_"], kw["component"], input_=kw["input_"],
                            output=kw["output"], checks=kw["checks"], reasoning=kw["reasoning"], status=kw["status"])

    services = Services(permissions=permissions, objects=objects or ObjectStore(pool), config=config, settings=settings,
                        templates=load_templates(), model=model, tools=tools, guardrails=guardrails, indexes=indexes,
                        policies=policies, case_facts=case_facts, record_step=record_step, clock=clock)
    services.registry = registry()
    return services
