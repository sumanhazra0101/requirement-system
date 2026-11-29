"""The consolidation layer (consolidation-layer-spec.md): the BRD and the ERD, with a checked rationale for every
requirement, the critics, the Policy Agent, the Guardrails check and hold, and the review pack."""
from reqagent.core.enums import ReasonCode


class Failed(Exception):
    """A step that ends the layer's run with consolidation.failed (§10)."""

    def __init__(self, reason: ReasonCode, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = reason, detail
