"""What a model step writes before its answer: the evidence behind it, never its own reasoning.

Claude's safeguards decline a request whose output has a `reasoning` field or asks for "numbered thoughts" (category
reasoning_extraction: billed, and retrying does not help); the evidence behind a result is allowed. So the model is asked
for an `evidence_trail`: numbered notes, each citing the IDs it relies on. It comes back as `reasoning`, the name the
checks and records use, so everything after the model call is unchanged."""
import dspy

DESCRIPTION = "The evidence behind the answer: short numbered notes, each citing in `refs` the IDs it relies on."


class EvidenceFirst(dspy.Module):
    """Like dspy.ChainOfThought, but the field written first is the evidence trail. With keep_trail=False (a template's
    `internal` mode) the trail is written but dropped, and `signature` is the answer's alone."""

    def __init__(self, signature, trail_type=str, *, keep_trail: bool = True):
        super().__init__()
        self.keep_trail, self.answer_signature = keep_trail, signature
        self.predict = dspy.Predict(signature.prepend(name="evidence_trail", field=dspy.OutputField(desc=DESCRIPTION),
                                                      type_=trail_type))
        # what the module returns (the trail as `reasoning`): answers are parsed and checked against it
        self.returned = signature.prepend(name="reasoning", field=dspy.OutputField(desc=DESCRIPTION), type_=trail_type)

    @property
    def signature(self):
        return self.returned if self.keep_trail else self.answer_signature

    def forward(self, **inputs):
        values = dict(self.predict(**inputs))
        trail = values.pop("evidence_trail")
        return dspy.Prediction(**(values | ({"reasoning": trail} if self.keep_trail else {})))
