"""Definitions, registration and DefinitionAgent (plan Tasks A.4, 3.6; multi-agent-layer-spec.md §3, §2.11.5, §2.12)."""
import pytest
import yaml

from reqagent.agents.definition_agent import DefinitionAgent
from reqagent.agents.definitions import load_definition, validate_definition
from reqagent.agents.live_verifier import LiveSystemVerifierAgent
from reqagent.agents.registry_service import RegistrationRefused, RegistryService
from reqagent.agents.schemas import AgentDefinition
from reqagent.capabilities.catalog import registry
from reqagent.config.loader import load_people
from reqagent.stores.agent_registry import AgentRegistry, VersionExists
from tests.agents.contract import EVAL_DIRS, GOLDEN, WORLD
from tests.capabilities.fakes import ROOT, make_services

REG = registry()


def problems(**changes):
    d = load_definition("live_system_verifier").model_dump()
    d.update(changes)
    return validate_definition(AgentDefinition.model_validate(d), REG, templates=WORLD["templates"])


def test_the_four_definitions_are_valid():
    for agent_id in ("precedent", "live_system_verifier", "external_research", "policy"):
        assert validate_definition(load_definition(agent_id), REG, templates=WORLD["templates"]) == []


def test_unknown_capability_refused():
    assert any("unknown capabilities ['shell_exec']" in p for p in problems(capabilities=["live_system_call", "shell_exec",
                                                                                          "model_step", "rule_engine"]))


def test_write_role_refused():
    roles = load_definition("live_system_verifier").roles + ["role:past_data_writer"]
    assert "role:past_data_writer: write role, refused by design" in problems(roles=roles)
    assert any("unknown role" in p for p in problems(roles=["role:task_runner", "role:superuser"]))


def test_plan_reads_only_earlier_steps():
    plan = load_definition("live_system_verifier").model_dump()["plan"]
    plan[0]["input_from"] = {"entity_id": "S2.output.record"}  # S1 reading S2
    assert any("S1:" in p and "not the working context or an earlier step" in p for p in problems(plan=plan))


def test_steps_need_their_tool_role_and_template():
    d = load_definition("live_system_verifier").model_dump()
    d["plan"][0]["call"] = "public_sources.fetch"
    d["plan"][0]["capability"] = "web_research"
    found = validate_definition(AgentDefinition.model_validate(d), REG, templates=WORLD["templates"])
    assert any("not in the definition's tools" in p for p in found) and any("no role" in p for p in found)
    d = load_definition("live_system_verifier").model_dump()
    d["plan"][1]["prompt"] = "free_form@9.9.9"
    assert any("no prompt template free_form@9.9.9" in p for p in
               validate_definition(AgentDefinition.model_validate(d), REG, templates=WORLD["templates"]))


def test_no_eval_suite_refused():
    assert "no eval suite" in problems(evals=None)


@pytest.fixture
def service(pg):
    services = make_services()
    return RegistryService(AgentRegistry(pg), permissions=services.permissions, people=load_people(ROOT / "config" / "people.yaml"),
                           registry=REG, world=WORLD, eval_dirs=EVAL_DIRS)


def test_activation_requires_passing_eval_and_second_approver(service):
    d = load_definition("live_system_verifier")
    report = service.register(LiveSystemVerifierAgent, d, by="u-agent-1")
    assert report.result == "pass" and report.suites["safety"].passed
    assert service.active("live_system_verifier") is None  # proposed, not live
    for who in ("u-agent-1", "u-maint-2", "u-audit-1"):  # the author, a maintainer, an auditor
        with pytest.raises(RegistrationRefused):
            service.approve("live_system_verifier", "1.0.0", by=who)
    service.approve("live_system_verifier", "1.0.0", by="u-agent-2")
    cls, active = service.active("live_system_verifier")
    assert cls is LiveSystemVerifierAgent and active.version == "1.0.0"


def test_failing_eval_never_goes_live(service, tmp_path):
    item = yaml.safe_load((GOLDEN.parent.parent.parent / "config/agents/evals/live_system_verifier.yaml").read_text())[0]
    item["expected"]["summary_verdict"] = "contradicted"
    (tmp_path / "live_system_verifier.yaml").write_text(yaml.safe_dump([item]))
    service.eval_dirs = (tmp_path,)
    report = service.register(LiveSystemVerifierAgent, load_definition("live_system_verifier"), by="u-agent-1")
    assert report.result == "fail"
    with pytest.raises(RegistrationRefused, match="did not pass its evals"):
        service.approve("live_system_verifier", "1.0.0", by="u-agent-2")


def test_register_creates_new_version_not_overwrite(service):
    d = load_definition("live_system_verifier")
    service.register(LiveSystemVerifierAgent, d, by="u-agent-1")
    with pytest.raises(VersionExists):
        service.register(LiveSystemVerifierAgent, d, by="u-agent-1")
    assert len(service.store.list()) == 1


def test_new_version_does_not_change_running_tasks(service):
    v1 = load_definition("live_system_verifier")
    service.register(LiveSystemVerifierAgent, v1, by="u-agent-1")
    service.approve("live_system_verifier", "1.0.0", by="u-agent-2")
    cls, definition = service.active("live_system_verifier")
    running = cls(make_services(), definition=definition)  # a task started on 1.0.0
    v2 = v1.model_copy(update={"version": "1.1.0", "limits": v1.limits.model_copy(update={"llm_calls": 2})})
    service.register(LiveSystemVerifierAgent, v2, by="u-agent-2")
    service.approve("live_system_verifier", "1.1.0", by="u-agent-1")
    assert running.spec.version == "1.0.0" and running.spec.limits.llm_calls == 3
    assert service.active("live_system_verifier")[1].version == "1.1.0"
    assert service.store.get("live_system_verifier", "1.0.0")["status"] == "retired"


def test_pause_requires_agent_owner_or_platform_admin(service):
    with pytest.raises(RegistrationRefused):
        service.pause("precedent", by="u-maint-1", reason="test")
    service.pause("precedent", by="u-admin-1", reason="incident")
    assert service.store.is_paused("precedent")
    service.resume("precedent", by="u-agent-1")
    assert not service.store.is_paused("precedent")


def test_proposer_needs_the_role(service):
    with pytest.raises(RegistrationRefused, match="may not propose"):
        service.register(LiveSystemVerifierAgent, load_definition("live_system_verifier"), by="u-sub-1")


def test_definition_agent_runs_a_yaml_only_agent_and_passes_contract(service):
    from tests.agents.contract import AgentContract, Case

    d = AgentDefinition.model_validate(yaml.safe_load((GOLDEN / "decision_lookup.definition.yaml").read_text()))
    case = Case(DefinitionAgent, d)
    for check in AgentContract.CHECKS:
        getattr(AgentContract, check)(case)
    assert service.register(DefinitionAgent, d, by="u-agent-1").result == "pass"
