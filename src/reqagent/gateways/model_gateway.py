"""Model gateway (plan Task 4.4; technology selection §2): the only way to a language model. It
- applies model policy: a part whose package is `local_only` (or `none`) never reaches a model;
- picks the model per step from config/models.yaml (`primary` or `strong`) and tries the providers in order
  (Gemini, then Groq, then Ollama), retrying a rate limit after each backoff, then falling back to the next provider;
- runs DSPy with the JSONAdapter and DSPy's cache on; API keys come only from the Keychain (get_secret);
- counts calls and tokens per step and enforces a per-case call budget (config/limits.yaml `case.model_calls` unless
  given); with a pool, it writes one app.model_calls row per call (live or replayed) and counts the budget there, so the
  budget holds across gateways and restarts;
- records every call (request hash -> outputs) under the recordings directory, and in replay mode answers from the
  recording with no model call at all.
It returns the module's outputs as JSON data; the caller validates them."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import os
import re

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # LiteLLM (Ollama calls): no price-list download

import dspy
import yaml
from dspy.utils.exceptions import LMError, LMRateLimitError, LMServerError, LMTimeoutError, LMTransportError
from pydantic import TypeAdapter

from reqagent.core.enums import ReasonCode
from reqagent.core.settings import Settings, get_secret
from reqagent.observability import tracing
from reqagent.stores.model_calls import ModelCalls

ROOT = Path(__file__).resolve().parents[3]
JSON = TypeAdapter(Any)


def _no_mock(e: BaseException):
    while e is not None:
        if type(e).__name__ == "NoMock":
            return e
        e = e.__cause__ or e.__context__
    return None


class JSONAdapter(dspy.JSONAdapter):
    """DSPy's JSONAdapter with no response_format, so any provider takes the same request. Strict schemas differ by
    provider (Groq rejects a free-form map, Gemini empties it) and JSON mode is not universal (Anthropic has none); the
    prompt asks for JSON, DSPy parses it, and our own code validates every answer."""

    def _prepare_response_format(self, lm, lm_kwargs, signature):
        return None


def _message(e: Exception) -> str:
    return re.sub(r"^\[[^\]]*\]\s*", "", str(e))[:200]  # without DSPy's "[model]" prefix


class ModelRefused(LMError):
    """The model's safety filter declined the request. Retrying the same model repeats it (and each is billed); another
    model may answer."""


class ModelCallFailed(Exception):
    def __init__(self, reason: ReasonCode, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


def default_lm(model: str, settings: Settings) -> dspy.LM | None:
    """A DSPy LM for a provider/model name, or None when its key is not in the Keychain (the provider is skipped)."""
    provider = model.split("/", 1)[0]
    if provider == "claude_service":  # the local Claude HTTP service: no key
        from reqagent.gateways.claude_service import ClaudeServiceLM

        return ClaudeServiceLM(model.split("/", 1)[1], settings.claude_service_url, settings.llm_timeout_s,
                               settings.claude_service_workdir)
    if provider in ("ollama", "ollama_chat"):  # a local server: no key
        return dspy.LM(model, api_base=settings.ollama_url, cache=True, num_retries=0, timeout=settings.llm_timeout_s,
                       max_tokens=settings.llm_max_tokens, num_ctx=settings.ollama_num_ctx)
    key = get_secret(f"{provider}_api_key")  # any provider DSPy supports, by its standard key name
    return dspy.LM(model, api_key=key, cache=True, num_retries=0, timeout=settings.llm_timeout_s,
                   max_tokens=settings.llm_max_tokens) if key else None


class ModelGateway:
    def __init__(self, models: dict, settings: Settings | None = None, *, recordings: Path | None = None,
                 replay: bool | None = None, make_lm=None, sleep=time.sleep, backoff=(1, 2, 4), max_calls: int | None = None,
                 pool=None, objects=None):
        self.settings = settings or Settings()
        self.models = models
        self.recordings = Path(recordings or self.settings.data_dir / "recordings")
        self.replay = self.settings.replay if replay is None else replay
        if make_lm is None and self.settings.mock_model:
            from reqagent.gateways import mock_model

            mock_model._register_steps()
            make_lm = mock_model.mock_lm
        self.make_lm = make_lm or (lambda model: default_lm(model, self.settings))
        if max_calls is None:
            max_calls = yaml.safe_load((ROOT / "config" / "limits.yaml").read_text())["case"]["model_calls"]
        self.sleep, self.backoff, self.max_calls = sleep, backoff, max_calls
        self.calls = ModelCalls(pool) if pool is not None else None
        self.objects = objects  # where each call's prompt is kept, under its case (case/<id>/prompts/<step>/)
        self.usage: dict[str, dict[str, int]] = {}
        self.calls_by_case: dict[str, int] = {}
        self._lms: dict[str, Any] = {}

    def order(self, step: str) -> list[str]:
        """The models tried for a step, in order: its own tier first (primary or strong), then the fallbacks."""
        s = self.settings
        names = {"primary": s.llm_primary, "strong": s.llm_strong, "fallback": s.llm_fallback, "offline": s.llm_offline}
        tier = self.models["steps"][step]
        order = [names[tier if p == "primary" else p] for p in self.models["providers"]]
        if tier == "strong":  # a strong step tries the primary model next, before the other providers
            order.insert(1, names["primary"])
        return list(dict.fromkeys(order))

    def run(self, module, inputs: dict, *, step: str, case_id: str, run_id: str | None = None, part_policies=()) -> dict:
        if blocked := sorted({p for p in part_policies if p != "external_allowed"}):
            raise ModelCallFailed(ReasonCode.internal_error, f"model policy {blocked[0]}: these parts may not reach a model")
        sig = module.predictors()[0].signature  # a Predict, or the Predict inside a ChainOfThought
        key = hashlib.sha256(json.dumps({"step": step, "instructions": sig.instructions, "fields": list(sig.fields),
                                         "inputs": inputs}, sort_keys=True, default=str).encode()).hexdigest()
        path = self.recordings / step / f"{key}.json"
        use = self.usage.setdefault(step, {"calls": 0, "replayed": 0, "tokens_in": 0, "tokens_out": 0})
        started = datetime.now(timezone.utc)
        log = {"model": None, "outcome": "failed", "response": None}
        try:
            out = self._run(module, sig, inputs, key, path, use, started, step=step, case_id=case_id, run_id=run_id, log=log)
            log["response"] = out
            return out
        except ModelCallFailed as e:
            log["outcome"] = f"failed: {e.detail}"[:500]
            if log.get("called") and self.calls:  # a model was asked and none answered: counted by the model evals
                # charged to the model the step meant to use, the first in its chain
                self.calls.add(case_id=case_id, run_id=run_id, step=step, model=self.order(step)[0], tokens_in=0, tokens_out=0,
                               replayed=False, started_at=started, ended_at=datetime.now(timezone.utc),
                               outcome="refused" if "safety filter" in e.detail else "failed", detail=e.detail[:500])
            raise
        finally:
            self._log_prompt(sig, inputs, step, case_id, run_id, started, key, log)

    def _log_prompt(self, sig, inputs, step, case_id, run_id, started, key, log) -> None:
        """Keep the prompt exactly as the model saw it (system text and messages), with the model, outcome and answer."""
        if self.objects is None:
            return
        try:
            shown = JSONAdapter().format(sig, [], inputs)
            prompt = {"system": shown.system if isinstance(shown.system, str) else str(shown.system),
                      "messages": [{"role": m.role, "text": "".join(getattr(p, "text", "") for p in m.parts)} for m in shown.messages]}
        except Exception as e:  # noqa: BLE001 - the inputs did not fit the signature: keep what was given
            prompt = {"system": sig.instructions, "messages": [], "not_rendered": f"{type(e).__name__}: {str(e)[:200]}"}
        record = {"step": step, "case_id": case_id, "run_id": run_id, "at": started.isoformat(), **log, "prompt": prompt}
        name = f"case/{case_id}/prompts/{step}/{started.strftime('%Y%m%dT%H%M%S%f')}-{key[:8]}.json"
        self.objects.put(name, json.dumps(record, ensure_ascii=False, default=str).encode(), content_type="application/json")

    def _run(self, module, sig, inputs, key, path, use, started, *, step, case_id, run_id, log) -> dict:
        with tracing.span("service.model_gateway", case_id=case_id, run_id=run_id) as span:
            if self.replay:
                if not path.exists():
                    span.fail(ReasonCode.internal_error)
                    raise ModelCallFailed(ReasonCode.internal_error, f"no_recording for step {step} ({key[:12]})")
                use["replayed"] += 1
                recorded = json.loads(path.read_text())
                self._record(case_id, run_id, step, recorded.get("model"), {}, True, started)
                log.update(model=recorded.get("model"), outcome="replayed")
                return recorded["outputs"]
            used = self.calls.live_calls(case_id) if self.calls else self.calls_by_case.get(case_id, 0)
            if used >= self.max_calls:
                raise ModelCallFailed(ReasonCode.limit_reached, f"{case_id} has used its {self.max_calls} model calls")
            self.calls_by_case[case_id] = self.calls_by_case.get(case_id, 0) + 1
            typed = {n: TypeAdapter(f.annotation).validate_python(inputs[n]) for n, f in sig.input_fields.items()}
            from reqagent.gateways.mock_model import CURRENT

            token = CURRENT.set((step, typed))  # what a mock model answers from; a real model ignores it
            log["called"] = True
            try:
                model, outputs, tokens = self._call(module, typed, step)
            finally:
                CURRENT.reset(token)
            use["calls"] += 1
            use["tokens_in"] += tokens.get("prompt_tokens") or 0
            use["tokens_out"] += tokens.get("completion_tokens") or 0
            span.set(model=model, provider=model.split("/", 1)[0], tokens_in=tokens.get("prompt_tokens"),
                     tokens_out=tokens.get("completion_tokens"))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"step": step, "model": model, "outputs": outputs}, indent=1))
            self._record(case_id, run_id, step, model, tokens, False, started)
            log.update(model=model, outcome="answered")
            return outputs

    def _record(self, case_id, run_id, step, model, tokens: dict, replayed: bool, started: datetime) -> None:
        if self.calls:
            self.calls.add(case_id=case_id, run_id=run_id, step=step, model=model, tokens_in=tokens.get("prompt_tokens") or 0,
                           tokens_out=tokens.get("completion_tokens") or 0, replayed=replayed, started_at=started,
                           ended_at=datetime.now(timezone.utc))

    def _lm(self, model: str):
        if model not in self._lms:
            self._lms[model] = self.make_lm(model)
        return self._lms[model]

    def _call(self, module, inputs: dict, step: str) -> tuple[str, dict, dict]:
        tried: list[str] = []  # each model's last error, reported if none answers
        for model in self.order(step):
            lm = self._lm(model)
            if lm is None:
                continue
            for delay in (0, *self.backoff):
                if delay:
                    self.sleep(delay)
                try:
                    with dspy.context(lm=lm, adapter=JSONAdapter()):
                        pred = module(**inputs)
                except (LMRateLimitError, LMServerError) as e:  # a rate limit, or "high demand": wait it out, then move on
                    last = f"{model}: {type(e).__name__}: {_message(e)}"
                    continue
                except (LMTransportError, LMTimeoutError, ModelRefused) as e:  # timed out, lost, or refused: the next model, at once
                    last = f"{model}: {_message(e)}" if isinstance(e, ModelRefused) else f"{model}: {type(e).__name__}"
                    break
                except LMError as e:
                    if no_mock := _no_mock(e):  # the mock model has no answer for this step: a set-up error, not an outage
                        raise ModelCallFailed(ReasonCode.internal_error, str(no_mock)) from e
                    raise ModelCallFailed(ReasonCode.tool_unavailable, f"{model}: {type(e).__name__}: {str(e)[:300]}") from e
                except ImportError as e:  # a package this provider needs is missing: set-up, not the model's answer
                    raise ModelCallFailed(ReasonCode.internal_error, f"{model}: {e}") from e
                except Exception as e:  # noqa: BLE001 - the answer did not parse into the signature's types
                    if no_mock := _no_mock(e):
                        raise ModelCallFailed(ReasonCode.internal_error, str(no_mock)) from e
                    raise ModelCallFailed(ReasonCode.invalid_reply, f"{model}: {type(e).__name__}: {str(e)[:200]}") from e
                history = getattr(lm, "history", None) or [{}]
                # by_alias: output fields named like keywords (a rationale step's `from`) keep their schema names
                return model, JSON.dump_python(dict(pred), mode="json", by_alias=True), history[-1].get("usage") or {}
            tried.append(last)
        raise ModelCallFailed(ReasonCode.tool_unavailable,
                              "; ".join(tried) or f"no provider for {step} has a key")
