"""The composition root: every real layer, wired behind the orchestrator's ports, from the settings.

    system = build_system()                      # REQAGENT_MOCK_MODEL=true runs without an API key
    case_id = run_package(system, "dataset/cases/RC-2026-0142/package-1", reviewer="scripted")

Layers meet only through the orchestrator: ingestion emits package.ingested into Runner.submit, the orchestrator calls
each layer's port, and a review decision comes back through the review service into Runner.resume_with.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

from reqagent.config.loader import load_config, load_people, load_policies
from reqagent.core.settings import Settings
from reqagent.stores import db

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class System:
    settings: Settings
    pool: object
    config: object
    policies: object
    objects: object
    gateway: object
    layers: SimpleNamespace  # context, agents, consolidation, publisher, review_channel, guardrail_owner, archive
    runner: object
    ingestion: object
    review: object = None  # the review service (decisions come back through it into the runner)
    holds: object = None  # the Guardrails hold service (the class owner's decisions)
    _own_pool: bool = field(default=False, repr=False)

    def close(self) -> None:
        self.runner.close()
        if self._own_pool:
            self.pool.close()


def build_system(settings: Settings | None = None, *, pool=None) -> System:
    from reqagent.agents.layer import AgentsLayer, build_services
    from reqagent.agents.policy import PolicyAgent, check_policies
    from reqagent.consolidation.layer import ConsolidationLayer
    from reqagent.context.layer import ContextLayer
    from reqagent.gateways.model_gateway import ModelGateway
    from reqagent.ingestion.layer import IngestionLayer
    from reqagent.orchestrator.runner import Runner
    from reqagent.publishing.archive import Archive
    from reqagent.publishing.publisher import Publisher
    from reqagent.review.channels import Channels
    from reqagent.review.holds import HoldService
    from reqagent.review.service import ReviewService
    from reqagent.stores.embeddings import embedder
    from reqagent.stores.objects import ObjectStore

    from reqagent.observability import tracing

    settings = settings or Settings()
    if settings.otlp_endpoint:  # every step's span goes to the Collector, then Jaeger (empty in tests: nothing sent)
        tracing.setup(settings.otlp_endpoint)
    own = pool is None
    if own:
        db.migrate(settings.database_url)
        pool = db.open_pool(settings.database_url, size=10)
    config = load_config(ROOT / "config")
    policies = load_policies(ROOT / "policies")
    people = load_people(ROOT / "config" / "people.yaml")
    objects = ObjectStore(pool)
    # each model call recorded, with its tokens; a rate limit is waited out for up to about two minutes (free tiers
    # limit requests per minute) before the next provider is tried
    gateway = ModelGateway(config.models, settings, pool=pool, backoff=(2, 5, 15, 30, 60), objects=objects)  # prompts kept per case
    vectors = embedder(settings)

    from reqagent.gateways.fixture_web import fixture_web

    # the public web is the dataset's fixture pages (a stand-in); live systems are the mock ticket server
    from reqagent.stores.agent_audit import AgentAudit

    services = build_services(pool, config, policies=policies, model=gateway, objects=objects, web=fixture_web(),
                              audit=AgentAudit(pool))  # every permission decision is kept
    agents = AgentsLayer(services)
    policy_agent = PolicyAgent(services)

    def run_policy_check(inp, *, deadline, attempt=1):
        # consolidation takes PolicyResults or None; the agents layer also returns its agent.completed
        _, results = check_policies(policy_agent, inp, deadline=deadline, attempt=attempt)
        return results

    layers = SimpleNamespace(
        context=ContextLayer(pool=pool, objects=objects, config=config, policies=policies, gateway=gateway, embedder=vectors),
        agents=agents,
        consolidation=ConsolidationLayer(pool=pool, objects=objects, config=config, policies=policies, gateway=gateway,
                                         check_policies=run_policy_check, embedder=vectors),
        publisher=None, review_channel=None, guardrail_owner=None, archive=None)
    channels = Channels(pool)
    review = ReviewService(pool, objects, people=people, channels=channels, config=config,
                           on_decision=lambda decision: runner.resume_with(decision.case_id, decision),
                           provenance=lambda case_id, key: layers.consolidation.provenance(case_id, key),  # the plan preview
                           case_tasks=lambda case_id: {k: t["agent"] for k, t in runner.state(case_id)["tasks"].items()})
    holds = HoldService(pool, objects, people=people, channels=channels,
                        on_hold_decision=lambda decided: runner.resume_hold(decided.case_id, decided))
    layers.publisher, layers.review_channel, layers.archive = Publisher(pool, objects), review, Archive(pool, objects)
    layers.guardrail_owner = holds  # the class owner decides a Guardrails hold (§4.10)
    runner = Runner(layers=layers, pool=pool, db_url=settings.database_url, config=config, grants=agents.grants)
    ingestion = IngestionLayer(pool, emit=runner.submit, store=objects, config=config)
    return System(settings=settings, pool=pool, config=config, policies=policies, objects=objects, gateway=gateway,
                  layers=layers, runner=runner, ingestion=ingestion, review=review, holds=holds, _own_pool=own)


def run_package(system: System, folder: str | Path, reviews: str | Path | None = None) -> str:
    """Ingest a package folder (its package.json and files) and run it through every layer. With `reviews` (a
    round-<n>.json folder or one decision file), the scripted reviewer answers each review; without, the case waits
    for a person in the review screen."""
    from reqagent.ingestion.sources import folder as from_folder
    from reqagent.review.scripted import ScriptedReviewer

    submission, files = from_folder(Path(folder))
    result = system.ingestion.ingest(submission, files)
    if reviews is not None and result.case_id:
        reviewer = ScriptedReviewer(reviews, system.review)
        while (pending := system.runner.pending(result.case_id)) and pending["kind"] == "review":
            reviewer.answer(pending["review_id"])
    return result.case_id
