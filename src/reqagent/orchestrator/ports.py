"""One port per participant of the master sequence diagram. The orchestrator talks to each layer only
through its port: commands go in, events come back. Fakes implement them for the conformance tests, and each
real layer implements the same port when it is stitched in. Ingestion reaches the orchestrator through
Runner.submit(PackageIngested); review and hold decisions come back through Runner.resume_with(...)."""
from typing import Protocol, runtime_checkable

from reqagent.core import messages as m


@runtime_checkable
class ContextPort(Protocol):
    def run(self, cmd: m.ContextRun) -> m.ContextCompleted | m.ContextFailed: ...
    def agent_task(self, case_id: str, task_id: str) -> m.AgentTask:
        """The agent_task body the context layer built and keeps. The orchestrator forwards it unchanged in agent.run
        and never stores it, so its own tables hold IDs and statuses only (§4.4)."""
        ...
    def revise(self, cmd: m.ContextRevise) -> m.ContextCompleted | m.ContextFailed: ...
    def update(self, cmd: m.ContextUpdate) -> m.ContextUpdated | m.ContextFailed: ...


@runtime_checkable
class AgentsPort(Protocol):
    def run(self, cmd: m.AgentRun) -> m.AgentCompleted: ...


@runtime_checkable
class ConsolidationPort(Protocol):
    def run(self, cmd: m.ConsolidationRun) -> m.ConsolidationCompleted | m.ConsolidationHeld | m.ConsolidationFailed: ...
    def resume(self, cmd: m.ConsolidationResume) -> m.ConsolidationCompleted | m.ConsolidationHeld | m.ConsolidationFailed: ...
    def finalize(self, cmd: m.ConsolidationFinalize) -> m.ConsolidationCompleted | m.ConsolidationFailed: ...
    def provenance(self, case_id: str, key: str) -> dict: ...  # the provenance index, IDs only (consolidation spec K10)


@runtime_checkable
class PublisherPort(Protocol):
    def publish(self, cmd: m.PublishRequest) -> m.PublishCompleted | m.PublishFailed: ...


@runtime_checkable
class ReviewChannelPort(Protocol):
    def post_review(self, cmd: m.ReviewRequest) -> None: ...
    def decision(self, case_id: str, review_id: str) -> m.ReviewDecided:
        """The review service keeps each decision with its comments and close reason. The orchestrator keeps only the
        decision's IDs and type, and fetches the close reason here when it forwards it in consolidation.finalize."""
        ...
    def post_plan(self, cmd: m.RevisionPlan) -> None: ...


@runtime_checkable
class GuardrailOwnerPort(Protocol):
    def post(self, cmd: m.GuardrailReviewRequest) -> None: ...
    def decision(self, case_id: str, hold_id: str) -> m.GuardrailReviewDecided: ...  # kept with its comments and reasons


@runtime_checkable
class ArchivePort(Protocol):
    def write(self, cmd: m.ArchiveWrite) -> m.ArchiveWritten: ...


PORTS = {"context": ContextPort, "agents": AgentsPort, "consolidation": ConsolidationPort, "publisher": PublisherPort,
         "review_channel": ReviewChannelPort, "guardrail_owner": GuardrailOwnerPort, "archive": ArchivePort}
