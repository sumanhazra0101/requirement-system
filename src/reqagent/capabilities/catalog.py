"""Every capability, for the registry the agents layer runs with (multi-agent-layer-spec.md §4.1)."""
from reqagent.capabilities.base import CapabilityRegistry
from reqagent.capabilities.live_system import LiveSystemRead
from reqagent.capabilities.model_step import ModelStep
from reqagent.capabilities.policy_read import PolicyRegistryRead
from reqagent.capabilities.retrieval import CaseSearch, KnowledgeSearch, PastDataSearch
from reqagent.capabilities.rules import RuleEngine
from reqagent.capabilities.web import PublicSourcesFetch, PublicSourcesSearch


def capabilities() -> list:
    return [ModelStep(), RuleEngine(), CaseSearch(), PastDataSearch(), LiveSystemRead(), PublicSourcesSearch(),
            PublicSourcesFetch(), PolicyRegistryRead(), KnowledgeSearch()]


def registry() -> CapabilityRegistry:
    return CapabilityRegistry(capabilities())
