"""A mock language model for runs without an API key (`REQAGENT_MOCK_MODEL=true`).

Only the model's raw text is mocked. The gateway runs the same DSPy module with the JSONAdapter; the mock's answer
is formatted as JSON and parsed back into the step's typed output fields, and every layer's own checks run after
that exactly as with Gemini. Each step's mock in MOCKS builds its answer from the step's real inputs (it quotes the
parts it is given), so it works on any package, including new ones. Swap in a real key and nothing else changes."""
from contextvars import ContextVar
from typing import Callable

import dspy
from dspy.utils import DummyLM

CURRENT: ContextVar[tuple[str, dict]] = ContextVar("model_call")  # (step, typed inputs), set by the gateway per call
MOCKS: dict[str, Callable[[dict], dict]] = {}  # step -> inputs -> output fields


class NoMock(Exception):
    pass


class _Answers:
    """DummyLM takes the next answer from an iterator; this one computes it from the call being made."""

    def __iter__(self):
        return self

    def __next__(self) -> dict:
        step, inputs = CURRENT.get()
        if step not in MOCKS:
            raise NoMock(f"no mock for step {step}")
        # the model is asked for `evidence_trail` (gateways/evidence_trail.py); the mocks write it as `reasoning`
        return {("evidence_trail" if k == "reasoning" else k): v for k, v in MOCKS[step](inputs).items()}


def mock_lm(model: str):
    return DummyLM(_Answers(), adapter=dspy.JSONAdapter())


def _register_steps() -> None:
    """Each layer's mocks live next to this module, one file per layer, and register themselves on import."""
    import importlib
    import pkgutil

    from reqagent.gateways import mock_steps

    for info in pkgutil.iter_modules(mock_steps.__path__):
        importlib.import_module(f"{mock_steps.__name__}.{info.name}")
