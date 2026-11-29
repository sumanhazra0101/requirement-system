"""A model behind the local Claude HTTP service: POST {"prompt", "model"} -> {"success", "output", "error"}."""
from pathlib import Path

import dspy
import httpx
import pytest
from dspy.utils.exceptions import LMServerError, LMTransportError

from reqagent.core.settings import Settings
from reqagent.gateways.model_gateway import JSONAdapter, default_lm

SETTINGS = Settings(_env_file=None)


class Echo(dspy.Signature):
    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def lm_with(reply, sent):
    def post(url, json, timeout):
        sent.append((url, json))
        if isinstance(reply, Exception):
            raise reply
        return httpx.Response(200, json=reply, request=httpx.Request("POST", url))

    lm = default_lm("claude_service/sonnet", SETTINGS)
    lm.engine.post = post
    lm.cache = False  # DSPy's disk cache would answer a repeated prompt without calling the service
    return lm


def ask(lm):
    with dspy.context(lm=lm, adapter=JSONAdapter()):
        return dspy.Predict(Echo)(question="What is DLP-544?").answer


def test_a_claude_service_model_answers_through_the_service():
    sent = []
    lm = lm_with({"success": True, "output": '{"answer": "a ticket"}', "error": None}, sent)
    assert ask(lm) == "a ticket"
    url, body = sent[0]
    assert url == SETTINGS.claude_service_url == "http://127.0.0.1:9999/claude"
    assert body["model"] == "sonnet" and "What is DLP-544?" in body["prompt"]


def test_a_failed_answer_is_a_provider_error_the_gateway_can_retry():
    lm = lm_with({"success": False, "output": "", "error": "usage limit reached"}, [])
    with pytest.raises(LMServerError, match="usage limit"):
        ask(lm)


def test_the_service_down_moves_to_the_next_model():
    lm = lm_with(httpx.ConnectError("connection refused"), [])
    with pytest.raises(LMTransportError):
        ask(lm)


# the proxy reports a refusal in `output` (the CLI's JSON); `error` only says the CLI failed
REFUSED = {"success": False, "error": "Claude CLI failed after 1 attempts",
           "output": '{"stop_reason":"refusal","result":"API Error: Sonnet 5.5\'s safeguards flagged this message ... '
                     'Details: `[reasoning_extraction]`"}'}


def test_a_refusal_moves_to_the_next_model_without_retrying(tmp_path):
    """A refusal repeats on every retry of the same model and each is billed: one call, then the next model."""
    from reqagent.gateways.model_gateway import ModelGateway

    refused, answered, slept = [], [], []
    lms = {"claude_service/sonnet": lm_with(REFUSED, refused),
           "claude_service/haiku": lm_with({"success": True, "output": '{"answer": "from haiku"}'}, answered)}
    settings = SETTINGS.model_copy(update={"llm_strong": "claude_service/sonnet", "llm_primary": "claude_service/haiku"})
    gw = ModelGateway({"providers": ["primary"], "steps": {"organise_topics": "strong"}}, settings, recordings=tmp_path,
                      sleep=slept.append, backoff=(1, 2, 4), make_lm=lms.get)
    out = gw.run(dspy.Predict(Echo), {"question": "q"}, step="organise_topics", case_id="RC-2026-0142")
    assert out["answer"] == "from haiku" and len(refused) == 1 and slept == []
    assert refused[0][1]["max_retries"] == 1  # nor does the service retry it


def test_when_every_model_fails_each_ones_error_is_reported(tmp_path):
    from reqagent.gateways.model_gateway import ModelCallFailed, ModelGateway

    lms = {"claude_service/sonnet": lm_with(REFUSED, []), "claude_service/haiku": lm_with(REFUSED, [])}
    settings = SETTINGS.model_copy(update={"llm_strong": "claude_service/sonnet", "llm_primary": "claude_service/haiku"})
    gw = ModelGateway({"providers": ["primary"], "steps": {"organise_topics": "strong"}}, settings, recordings=tmp_path,
                      make_lm=lms.get)
    with pytest.raises(ModelCallFailed) as e:
        gw.run(dspy.Predict(Echo), {"question": "q"}, step="organise_topics", case_id="RC-2026-0142")
    assert "claude_service/sonnet: refused by the model's safety filter (reasoning_extraction)" in e.value.detail
    assert "claude_service/haiku: refused" in e.value.detail


def test_calls_run_in_a_folder_with_no_project_instructions(tmp_path):
    """Claude Code loads the CLAUDE.md of the folder it runs in into every call; the proxy's default folder has one
    asking the model to write out its thinking, which Sonnet 5.5 declines (reasoning_extraction)."""
    sent = []
    lm = lm_with({"success": True, "output": '{"answer": "ok"}'}, sent)
    ask(lm)
    folder = sent[0][1]["working_dir"]
    assert folder == str(SETTINGS.claude_service_workdir.resolve()) and not any(
        (p / "CLAUDE.md").exists() for p in [SETTINGS.claude_service_workdir.resolve(), *SETTINGS.claude_service_workdir.resolve().parents])


def test_calls_still_name_a_real_folder_after_the_project_folder_is_renamed(tmp_path, monkeypatch):
    """A server started before the project folder was renamed kept sending the old path; the service, finding no such
    folder, ran Claude in its own folder, whose CLAUDE.md brought the reasoning_extraction refusals back."""
    (tmp_path / "old").mkdir()
    monkeypatch.chdir(tmp_path / "old")
    sent = []
    lm = lm_with({"success": True, "output": '{"answer": "ok"}'}, sent)
    (tmp_path / "old").rename(tmp_path / "new")
    ask(lm)
    folder = sent[0][1]["working_dir"]
    assert Path(folder).is_dir() and Path(folder).is_relative_to((tmp_path / "new").resolve())
