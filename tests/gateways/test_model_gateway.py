"""Model gateway: model policy, budgets, rate-limit fallback, usage, record and replay (plan Task 4.4)."""
import json
import os

import dspy
import pydantic
import keyring
import pytest
from dspy.utils import DummyLM
from dspy.utils.exceptions import LMRateLimitError

from reqagent.core.enums import ReasonCode
from reqagent.core.settings import Settings
from reqagent.gateways.model_gateway import ModelCallFailed, ModelGateway, default_lm
from tests.context.fakes import MemoryKeyring

MODELS = {"providers": ["primary", "fallback", "offline"], "steps": {"extract_items": "primary", "organise_topics": "strong"}}
SETTINGS = Settings(_env_file=None)


class Echo(dspy.Signature):
    """Repeat the question."""
    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


class RateLimited(DummyLM):
    def __init__(self):
        super().__init__([])
        self.tries = 0

    def __call__(self, *a, **k):
        self.tries += 1
        raise LMRateLimitError(message="429 quota exceeded", model="gemini", provider="gemini")


class Forbidden(DummyLM):
    """Fails the test if anything reaches it."""

    def __init__(self):
        super().__init__([])

    def __call__(self, *a, **k):
        raise AssertionError("a model was called")


class Counted(DummyLM):
    """A DummyLM that reports token usage like a real provider."""

    def __call__(self, *a, **k):
        out = super().__call__(*a, **k)
        self.history[-1]["usage"] = {"prompt_tokens": 120, "completion_tokens": 30}
        return out


def gateway(tmp_path, lms: dict, **kw):
    return ModelGateway(MODELS, SETTINGS, recordings=tmp_path, make_lm=lms.get, sleep=lambda s: None, **kw)


def run(gw, question="What is DLP-482?", **kw):
    return gw.run(dspy.Predict(Echo), {"question": question}, step="extract_items", case_id="RC-2026-0142", **kw)


@pytest.mark.parametrize("policy", ["local_only", "none"])
def test_local_only_part_never_sent(tmp_path, policy):
    gw = gateway(tmp_path, {SETTINGS.llm_primary: Forbidden()})
    with pytest.raises(ModelCallFailed) as e:
        run(gw, part_policies=["external_allowed", policy])
    assert policy in e.value.detail and gw.usage == {} and not list(tmp_path.rglob("*.json"))


def test_budget_exceeded_raises_limit_reached(tmp_path):
    gw = gateway(tmp_path, {SETTINGS.llm_primary: DummyLM([{"answer": "a"}, {"answer": "b"}])}, max_calls=1)
    assert run(gw) == {"answer": "a"}
    with pytest.raises(ModelCallFailed) as e:
        run(gw, "another question")
    assert e.value.reason == ReasonCode.limit_reached


def test_rate_limit_falls_back_to_groq(tmp_path):
    slept = []
    primary = RateLimited()
    gw = ModelGateway(MODELS, SETTINGS, recordings=tmp_path, sleep=slept.append, backoff=(1, 2),
                      make_lm={SETTINGS.llm_primary: primary, SETTINGS.llm_fallback: DummyLM([{"answer": "from groq"}])}.get)
    assert run(gw) == {"answer": "from groq"}
    assert primary.tries == 3 and slept == [1, 2]  # one try, then a retry after each backoff, then the next provider
    assert gw.usage["extract_items"]["calls"] == 1
    assert json.loads(next(tmp_path.rglob("*.json")).read_text())["model"] == SETTINGS.llm_fallback


def test_every_provider_rate_limited_fails_cleanly(tmp_path):
    gw = gateway(tmp_path, {m: RateLimited() for m in (SETTINGS.llm_primary, SETTINGS.llm_fallback, SETTINGS.llm_offline)})
    with pytest.raises(ModelCallFailed) as e:
        run(gw)
    assert e.value.reason == ReasonCode.tool_unavailable


def test_replay_returns_recorded_answer_with_zero_calls(tmp_path):
    live = gateway(tmp_path, {SETTINGS.llm_primary: DummyLM([{"answer": "recorded"}])})
    assert run(live) == {"answer": "recorded"}
    replay = gateway(tmp_path, {m: Forbidden() for m in (SETTINGS.llm_primary, SETTINGS.llm_fallback, SETTINGS.llm_offline)},
                     replay=True)
    assert run(replay) == {"answer": "recorded"}
    assert replay.usage["extract_items"] == {"calls": 0, "replayed": 1, "tokens_in": 0, "tokens_out": 0}


def test_replay_missing_recording_fails_clearly(tmp_path):
    with pytest.raises(ModelCallFailed) as e:
        run(gateway(tmp_path, {}, replay=True))
    assert e.value.reason == ReasonCode.internal_error and "no_recording" in e.value.detail


def test_usage_counted_per_step(tmp_path):
    gw = gateway(tmp_path, {SETTINGS.llm_primary: DummyLM([{"answer": "a"}, {"answer": "b"}]),
                            SETTINGS.llm_strong: DummyLM([{"answer": "c"}])})
    run(gw)
    run(gw, "second")
    gw.run(dspy.Predict(Echo), {"question": "q"}, step="organise_topics", case_id="RC-2026-0142")
    assert gw.usage["extract_items"]["calls"] == 2 and gw.usage["organise_topics"]["calls"] == 1


def test_unparseable_answer_is_invalid_reply(tmp_path):
    gw = gateway(tmp_path, {SETTINGS.llm_primary: DummyLM([{"wrong_field": "x"}] * 3)})
    with pytest.raises(ModelCallFailed) as e:
        run(gw)
    assert e.value.reason == ReasonCode.invalid_reply


def test_keys_only_from_the_keychain(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no .env here, so the key can only come from the Keychain
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    before = keyring.get_keyring()
    keyring.set_keyring(MemoryKeyring({("reqagent", "gemini_api_key"): "test-key-not-real"}))
    try:
        assert default_lm(SETTINGS.llm_primary, SETTINGS).kwargs["api_key"] == "test-key-not-real"
        assert default_lm(SETTINGS.llm_fallback, SETTINGS) is None  # no groq key: the provider is skipped
        assert "api_key" not in default_lm(SETTINGS.llm_offline, SETTINGS).kwargs  # Ollama needs no key
        gw = gateway(tmp_path, {SETTINGS.llm_primary: DummyLM([{"answer": "a"}])})
        run(gw)
        assert all("test-key-not-real" not in p.read_text() for p in tmp_path.rglob("*.json"))  # never written to a file
    finally:
        keyring.set_keyring(before)


@pytest.mark.live
@pytest.mark.skipif(os.environ.get("REQAGENT_LIVE") != "1", reason="calls the Gemini API: set REQAGENT_LIVE=1")
def test_live_gemini_call(tmp_path):
    gw = ModelGateway(MODELS, SETTINGS, recordings=tmp_path)
    assert run(gw, "Reply with the word ok.")["answer"]


@pytest.mark.spec("OB.4: tokens per call persisted for metrics")
def test_every_call_is_recorded_in_the_database(pg, tmp_path):
    from reqagent.stores.model_calls import ModelCalls

    live = gateway(tmp_path, {SETTINGS.llm_primary: Counted([{"answer": "a"}])}, pool=pg)
    run(live, run_id="run-RC-2026-0142-01")
    replay = gateway(tmp_path, {}, replay=True, pool=pg)
    run(replay, run_id="run-RC-2026-0142-02")
    rows = ModelCalls(pg).for_case("RC-2026-0142")
    keys = ("case_id", "run_id", "step", "model", "provider", "tokens_in", "tokens_out", "replayed")
    assert [{k: r[k] for k in keys} for r in rows] == [
        dict(zip(keys, ("RC-2026-0142", "run-RC-2026-0142-01", "extract_items", SETTINGS.llm_primary, "gemini", 120, 30, False))),
        dict(zip(keys, ("RC-2026-0142", "run-RC-2026-0142-02", "extract_items", SETTINGS.llm_primary, "gemini", 0, 0, True)))]
    assert all(r["started_at"] <= r["ended_at"] for r in rows)


def test_case_budget_holds_across_gateways_and_restarts(pg, tmp_path):
    """The budget counts the case's calls in the database, so a second gateway (or a restarted process) sees the first's."""
    first = gateway(tmp_path, {SETTINGS.llm_primary: DummyLM([{"answer": "a"}])}, pool=pg, max_calls=1)
    run(first)
    second = gateway(tmp_path, {SETTINGS.llm_primary: Forbidden()}, pool=pg, max_calls=1)
    with pytest.raises(ModelCallFailed) as e:
        run(second, "another question")
    assert e.value.reason == ReasonCode.limit_reached


def test_case_budget_defaults_to_the_configured_limit():
    assert ModelGateway(MODELS, SETTINGS).max_calls == 400  # config/limits.yaml case.model_calls


class Overloaded(RateLimited):
    """A provider answering 503 'high demand' (LMServerError) a given number of times, then answering."""

    def __init__(self, times: int):
        super().__init__()
        self.times = times

    def __call__(self, *a, **k):
        from dspy.utils.exceptions import LMServerError

        self.tries += 1
        if self.tries <= self.times:
            raise LMServerError(message="This model is currently experiencing high demand.", model="gemini", provider="gemini")
        return DummyLM([{"answer": "after the overload"}])(*a, **k)


def test_an_overloaded_model_is_waited_out_like_a_rate_limit(tmp_path):
    slept = []
    busy = Overloaded(times=2)
    gw = ModelGateway(MODELS, SETTINGS, recordings=tmp_path, sleep=slept.append, backoff=(1, 2, 4), make_lm={SETTINGS.llm_primary: busy}.get)
    assert run(gw) == {"answer": "after the overload"} and slept == [1, 2]


def test_a_strong_step_falls_back_to_the_primary_model_before_other_providers():
    gw = ModelGateway({"providers": ["primary", "fallback", "offline"], "steps": {"organise_topics": "strong"}}, SETTINGS)
    assert gw.order("organise_topics") == [SETTINGS.llm_strong, SETTINGS.llm_primary, SETTINGS.llm_fallback, SETTINGS.llm_offline]


class Hung(RateLimited):
    """A call that times out or loses its connection (LMTransportError), every time."""

    def __call__(self, *a, **k):
        from dspy.utils.exceptions import LMTransportError

        self.tries += 1
        raise LMTransportError(message="Request timed out", model="gemini", provider="gemini")


def test_a_hung_model_moves_to_the_next_model_without_waiting(tmp_path):
    slept, hung = [], Hung()
    gw = ModelGateway(MODELS, SETTINGS, recordings=tmp_path, sleep=slept.append, backoff=(1, 2, 4),
                      make_lm={SETTINGS.llm_strong: hung, SETTINGS.llm_primary: DummyLM([{"answer": "from primary"}])}.get)
    out = gw.run(dspy.Predict(Echo), {"question": "q"}, step="organise_topics", case_id="RC-2026-0142")
    assert out == {"answer": "from primary"} and hung.tries == 1 and slept == []


def test_model_calls_have_a_timeout():
    # the HTTP client's own default is 10 minutes, which looked like a stuck case
    assert default_lm(SETTINGS.llm_offline, SETTINGS).kwargs["timeout"] == SETTINGS.llm_timeout_s
    assert SETTINGS.llm_timeout_s <= 180


def test_ollama_gets_a_context_long_enough_for_a_window():
    # Ollama's default is 4096 tokens: a longer prompt would be cut short without an error
    assert default_lm(SETTINGS.llm_offline, SETTINGS).kwargs["num_ctx"] == SETTINGS.ollama_num_ctx >= 8192


class NotInstalled(RateLimited):
    def __call__(self, *a, **k):
        raise ImportError("litellm is required to use LiteLLM engine")


def test_a_missing_package_is_a_setup_error_not_a_bad_answer(tmp_path):
    from reqagent.core.enums import ReasonCode

    gw = ModelGateway(MODELS, SETTINGS, recordings=tmp_path, make_lm={SETTINGS.llm_primary: NotInstalled()}.get)
    with pytest.raises(ModelCallFailed) as e:
        run(gw)
    assert e.value.reason == ReasonCode.internal_error and "litellm" in e.value.detail


class Item(pydantic.BaseModel):
    quote: str
    inputs: dict[str, str]  # a free-form map, nested: strict schemas turn it into "no keys allowed"


class WithMap(dspy.Signature):
    question: str = dspy.InputField()
    items: list[Item] = dspy.OutputField()


class SchemaLM:
    supported_params = {"response_format"}
    supports_response_schema = True


def test_no_provider_specific_response_format_is_sent():
    # strict schemas differ by provider (Groq rejects a free-form map) and JSON mode is not universal (Anthropic has
    # none): the prompt asks for JSON and our own code validates every answer
    from reqagent.gateways.model_gateway import JSONAdapter

    for signature in (WithMap, Echo):
        kwargs = {}
        JSONAdapter()._prepare_response_format(SchemaLM(), kwargs, signature)
        assert "response_format" not in kwargs


@pytest.mark.parametrize("model, env", [("openai/gpt-5-mini", "OPENAI_API_KEY"), ("mistral/mistral-small", "MISTRAL_API_KEY"),
                                        ("groq/openai/gpt-oss-120b", "GROQ_API_KEY")])
def test_any_provider_works_from_its_name_and_its_standard_key(tmp_path, monkeypatch, model, env):
    monkeypatch.chdir(tmp_path)  # no .env here
    before = keyring.get_keyring()
    keyring.set_keyring(MemoryKeyring())
    try:
        monkeypatch.delenv(env, raising=False)
        assert default_lm(model, SETTINGS) is None  # no key: the provider is skipped, never a crash
        monkeypatch.setenv(env, "k-test")
        assert default_lm(model, SETTINGS).kwargs["api_key"] == "k-test"
    finally:
        keyring.set_keyring(before)


@pytest.mark.parametrize("model", ["anthropic/claude-opus-5-5", "gemini/gemini-3.5-flash-lite", "ollama_chat/qwen3:4b-instruct"])
def test_every_provider_gets_the_same_output_limit(tmp_path, monkeypatch, model):
    # unset, each provider picks its own (Anthropic: the model's 128k ceiling, thinking included)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k-test")
    monkeypatch.setenv("GEMINI_API_KEY", "k-test")
    assert default_lm(model, SETTINGS).kwargs["max_tokens"] == SETTINGS.llm_max_tokens == 16000


def test_every_prompt_is_logged_with_its_outcome(tmp_path):
    """Each call's prompt, as the model saw it, is kept with the case: the model, the outcome and the answer."""
    import json as _json

    from tests.capabilities.fakes import MemoryObjects

    objects = MemoryObjects()
    gw = ModelGateway(MODELS, SETTINGS, recordings=tmp_path, objects=objects,
                      make_lm={SETTINGS.llm_primary: DummyLM([{"answer": "a ticket"}])}.get)
    run(gw, question="What is DLP-544?")
    [key] = objects.list("case/RC-2026-0142/prompts/extract_items/")
    rec = _json.loads(objects.get(key))
    assert rec["step"] == "extract_items" and rec["model"] == SETTINGS.llm_primary and rec["outcome"] == "answered"
    assert "What is DLP-544?" in _json.dumps(rec["prompt"]["messages"]) and rec["prompt"]["system"]
    assert rec["response"] == {"answer": "a ticket"}

    failing = ModelGateway(MODELS, SETTINGS, recordings=tmp_path / "f", objects=objects, sleep=lambda s: None, backoff=(),
                           make_lm={SETTINGS.llm_primary: RateLimited()}.get)
    with pytest.raises(ModelCallFailed):
        run(failing, question="Is DLP-482 live?")
    failed = [_json.loads(objects.get(k)) for k in objects.list("case/RC-2026-0142/prompts/extract_items/")]
    assert any(r["outcome"].startswith("failed") and r["response"] is None for r in failed)


def test_a_failed_call_is_recorded_too_with_its_outcome(pg, tmp_path):
    """Model evals count what failed and was refused, not only what answered."""
    from reqagent.stores.model_calls import ModelCalls

    ok = gateway(tmp_path, {SETTINGS.llm_primary: Counted([{"answer": "a"}])}, pool=pg)
    run(ok, run_id="run-RC-2026-0142-01")
    failing = ModelGateway(MODELS, SETTINGS, recordings=tmp_path / "f", pool=pg, sleep=lambda s: None, backoff=(),
                           make_lm={SETTINGS.llm_primary: RateLimited()}.get)
    with pytest.raises(ModelCallFailed):
        run(failing, question="Is DLP-482 live?", run_id="run-RC-2026-0142-01")
    rows = ModelCalls(pg).for_case("RC-2026-0142")
    assert [r["outcome"] for r in rows] == ["answered", "failed"]
    assert "RateLimited" in rows[1]["detail"] or "LMRateLimitError" in rows[1]["detail"]


def test_model_evals_summarise_each_step_and_model(pg, tmp_path):
    from reqagent.stores.model_calls import ModelCalls

    ok = gateway(tmp_path, {SETTINGS.llm_primary: Counted([{"answer": "a"}, {"answer": "b"}])}, pool=pg)
    run(ok, question="one")
    run(ok, question="two")
    failing = ModelGateway(MODELS, SETTINGS, recordings=tmp_path / "f", pool=pg, sleep=lambda s: None, backoff=(),
                           make_lm={SETTINGS.llm_primary: RateLimited()}.get)
    with pytest.raises(ModelCallFailed):
        run(failing, question="three")
    [row] = ModelCalls(pg).summary()
    assert (row["step"], row["calls"], row["answered"], row["failed"], row["refused"]) == ("extract_items", 3, 2, 1, 0)
    assert row["tokens_in_avg"] == 120 and row["answered_share"] == round(2 / 3, 4)
