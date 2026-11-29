"""Registering agents (multi-agent-layer-spec.md §3, §2.11.5, §2.12; plan Task A.4, GAP-021).

register(): the definition is checked (validate_definition) and its eval suite is run in replay mode; the version is
recorded as proposed, with the report. approve(): a second agent_owner, never the author, approves a version whose evals
passed; it becomes the active one. A new version never changes a task already running: the agents layer reads the
active definition when it starts a task. pause()/resume(): the agent owner or a platform admin."""
import importlib

from reqagent.agents import evals
from reqagent.agents.definitions import AGENTS, golden_items, validate_definition
from reqagent.agents.schemas import AgentDefinition


class RegistrationRefused(ValueError):
    pass


def class_path(cls) -> str:
    return f"{cls.__module__}:{cls.__qualname__}"


def load_class(path: str):
    module, _, name = path.partition(":")
    return getattr(importlib.import_module(module), name)


class RegistryService:
    def __init__(self, store, *, permissions, people: dict, registry, world: dict, eval_dirs=(AGENTS / "evals",)):
        self.store, self.permissions, self.people, self.registry = store, permissions, people, registry
        self.world, self.eval_dirs = world, eval_dirs  # config, settings, templates, policies for the eval harness

    def _roles(self, person_id: str) -> list[str]:
        person = self.people.get(person_id)
        return list(person.roles) if person else []

    def register(self, agent_cls, definition: AgentDefinition, *, by: str):
        if not self.permissions.person_may(by, self._roles(by), "propose_agent"):
            raise RegistrationRefused(f"{by} may not propose agent definitions")
        problems = validate_definition(definition, self.registry, templates=self.world["templates"], eval_dirs=self.eval_dirs)
        if problems:
            raise RegistrationRefused("; ".join(problems))
        report = evals.evaluate(agent_cls, definition, golden_items(definition.evals.golden_set, self.eval_dirs), **self.world)
        self.store.register(definition.model_dump(mode="json"), agent_class=class_path(agent_cls), by=by,
                            eval_report=report.model_dump(mode="json"))
        return report

    def approve(self, agent_id: str, version: str, *, by: str) -> None:
        row = self.store.get(agent_id, version)
        if row is None:
            raise RegistrationRefused(f"no {agent_id}@{version}")
        if not self.permissions.person_may(by, self._roles(by), "approve_agent", author=row["proposed_by"]):
            raise RegistrationRefused(f"{by} may not approve {agent_id}@{version}: a second agent_owner must")
        if (row["eval_report"] or {}).get("result") != "pass":
            raise RegistrationRefused(f"{agent_id}@{version} did not pass its evals")
        self.store.activate(agent_id, version, by=by)

    def active(self, agent_id: str):
        """(agent class, definition) of the active version, or None."""
        row = self.store.get(agent_id)
        return (load_class(row["agent_class"]), AgentDefinition.model_validate(row["definition"])) if row else None

    def pause(self, agent_id: str, *, by: str, reason: str) -> None:
        if not self.permissions.person_may(by, self._roles(by), "pause_agent"):
            raise RegistrationRefused(f"{by} may not pause agents")
        self.store.pause(agent_id, by=by, reason=reason)

    def resume(self, agent_id: str, *, by: str) -> None:
        if not self.permissions.person_may(by, self._roles(by), "resume_agent"):
            raise RegistrationRefused(f"{by} may not resume agents")
        self.store.resume(agent_id, by=by)
