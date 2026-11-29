"""The mock model: only the model's raw text is mocked, so DSPy's parsing and every check after it run as with Gemini."""
import dspy
import pytest
from pydantic import BaseModel

from reqagent.gateways import mock_model
from reqagent.gateways.model_gateway import ModelCallFailed, ModelGateway

MODELS = {"providers": ["primary"], "steps": {"echo_step": "primary"}}


class Item(BaseModel):
    quote: str
    part_id: str


class Echo(dspy.Signature):
    """Quote each part."""
    parts: list[dict] = dspy.InputField()
    items: list[Item] = dspy.OutputField()


@pytest.fixture
def gateway(tmp_path, monkeypatch):
    monkeypatch.setitem(mock_model.MOCKS, "echo_step",
                        lambda inputs: {"items": [{"quote": p["text"], "part_id": p["part_id"]} for p in inputs["parts"]]})
    return ModelGateway(MODELS, recordings=tmp_path, replay=False, make_lm=mock_model.mock_lm)


def test_mock_answer_is_built_from_the_real_inputs_and_parsed_into_the_signature_types(gateway):
    out = gateway.run(dspy.Predict(Echo), {"parts": [{"part_id": "p1", "text": "Blocking is a must."}]}, step="echo_step", case_id="RC-1")
    assert out == {"items": [{"quote": "Blocking is a must.", "part_id": "p1"}]}


def test_a_mock_answer_of_the_wrong_shape_fails_like_a_bad_model_answer(gateway, monkeypatch):
    monkeypatch.setitem(mock_model.MOCKS, "echo_step", lambda inputs: {"items": [{"quote": 7}]})
    with pytest.raises(ModelCallFailed) as e:
        gateway.run(dspy.Predict(Echo), {"parts": []}, step="echo_step", case_id="RC-1")
    assert e.value.reason == "invalid_reply"


def test_a_step_without_a_mock_fails_clearly(tmp_path):
    g = ModelGateway({"providers": ["primary"], "steps": {"other": "primary"}}, recordings=tmp_path, replay=False,
                     make_lm=mock_model.mock_lm)
    with pytest.raises(ModelCallFailed, match="no mock for step other"):
        g.run(dspy.Predict(Echo), {"parts": []}, step="other", case_id="RC-1")


def test_mock_mode_comes_from_settings(monkeypatch):
    monkeypatch.setenv("REQAGENT_MOCK_MODEL", "true")
    from reqagent.core.settings import Settings

    assert ModelGateway(MODELS, Settings(_env_file=None)).make_lm is mock_model.mock_lm
