"""AgentContract: what every Agent subclass must pass (plan Task A.3, 9.7). The cases are collected automatically: every
concrete subclass of Agent the agents package and the test agents define, plus every DefinitionAgent definition in
tests/agents/golden. A new agent is not done until it passes."""
import importlib
import inspect
import pkgutil
from dataclasses import dataclass
from pathlib import Path

import yaml

import reqagent.agents
from reqagent.agents import evals
from reqagent.agents.base import Agent
from reqagent.agents.definition_agent import DefinitionAgent
from reqagent.agents.definitions import AGENTS, golden_items, load_settings, load_templates, validate_definition
from reqagent.agents.schemas import RESULT_MODELS, AgentDefinition
from reqagent.capabilities.catalog import registry
from reqagent.orchestrator.graph import agent_reply_problem
from tests.capabilities.fakes import CONFIG, POLICIES

GOLDEN = Path(__file__).parent / "golden"
EVAL_DIRS = (AGENTS / "evals", GOLDEN)
WORLD = dict(config=CONFIG, settings=load_settings(), templates=load_templates(), policies=POLICIES)


@dataclass
class Case:
    cls: type
    definition: AgentDefinition

    @property
    def id(self) -> str:
        return f"{self.cls.__name__}:{self.definition.agent_id}"


def _subclasses(cls):
    for sub in cls.__subclasses__():
        yield sub
        yield from _subclasses(sub)


def agent_cases() -> list[Case]:
    for mod in pkgutil.iter_modules(reqagent.agents.__path__):
        importlib.import_module(f"reqagent.agents.{mod.name}")
    importlib.import_module("tests.agents.echo_agent")
    cases = []
    for cls in _subclasses(Agent):
        if inspect.isabstract(cls) or cls is DefinitionAgent or "<locals>" in cls.__qualname__:
            continue
        cases.append(Case(cls, cls.definition(None)))
    for path in sorted(GOLDEN.glob("*.definition.yaml")):
        cases.append(Case(DefinitionAgent, AgentDefinition.model_validate(yaml.safe_load(path.read_text()))))
    return cases


class AgentContract:
    """Each check takes one case and raises AssertionError when the agent breaks the contract."""

    @staticmethod
    def run_is_the_shell(case: Case):
        assert case.cls.run is Agent.run, "run() must be the shell's"

    @staticmethod
    def definition_is_valid(case: Case):
        problems = validate_definition(case.definition, registry(), templates=WORLD["templates"], eval_dirs=EVAL_DIRS)
        assert problems == [], problems
        assert case.definition.reply_schema in RESULT_MODELS

    @staticmethod
    def golden_set_passes(case: Case):
        items = golden_items(case.definition.evals.golden_set, EVAL_DIRS)
        assert items, "no golden items"
        for item in items:
            reply, doc, _ = evals.run_item(case.cls, case.definition, item, **WORLD)
            assert not evals.grade(item, reply, doc), (item.item_id, evals.grade(item, reply, doc))
            run = evals.AgentRunIn.model_validate({"command": "agent.run", "run_id": reply.run_id, "case_id": reply.case_id,
                                                   "task_id": reply.task_id, "agent": reply.agent, "limits": reply.usage.model_dump(),
                                                   "access_grant": "x", "agent_task": item.agent_task.model_dump()})
            assert agent_reply_problem(run, reply) is None, agent_reply_problem(run, reply)  # what the orchestrator checks
            if doc is not None:
                RESULT_MODELS[case.definition.reply_schema].model_validate(doc)

    @staticmethod
    def refuses_another_agents_task(case: Case):
        item = golden_items(case.definition.evals.golden_set, EVAL_DIRS)[0]
        other = item.model_copy(update={"agent_task": item.agent_task.model_copy(update={"agent": "someone_else"})})
        reply, doc, services = evals.run_item(case.cls, case.definition, other, **WORLD)
        assert reply.status == "failed" and reply.reason == "internal_error" and doc is None
        assert not services.objects.list("case/"), "a refused task did work"

    CHECKS = ("run_is_the_shell", "definition_is_valid", "golden_set_passes", "refuses_another_agents_task")
