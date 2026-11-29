"""A model served by the local Claude HTTP service (REQAGENT_CLAUDE_SERVICE_URL):
POST {"prompt", "model"} -> {"success", "output", "error"}. Model names: claude_service/<model> (sonnet, haiku, ...).

The service takes one prompt, so the request's system text and messages are joined into it; DSPy's JSONAdapter then
parses the JSON answer as from any other model. Errors map to DSPy's provider errors, so the gateway's retries and
fallbacks apply unchanged."""
import re
from pathlib import Path

import httpx
import dspy
from dspy.lm15 import Message, Response, TextPart, Usage, response_to_events
from dspy.utils.exceptions import LMServerError, LMTransportError

from reqagent.gateways.model_gateway import ModelRefused

PROVIDER = "claude_service"
REFUSAL = re.compile(r"safeguards flagged|stop_reason\W+refusal")


def _text(parts) -> str:
    return "".join(p.text for p in parts if isinstance(p, TextPart))


class ClaudeServiceEngine:
    def __init__(self, url: str, model: str, timeout: float, workdir: Path):
        self.url, self.model, self.timeout = url, model, timeout
        # Claude Code loads the CLAUDE.md of the folder it runs in into every call; the proxy's default folder has one that
        # asks the model to write out its thinking, which Sonnet 5.5 declines even for "say hello" (reasoning_extraction)
        self.workdir = Path(workdir)
        self.post = httpx.post

    def folder(self) -> str:
        # resolved on every call: a path fixed at start-up goes stale when the project folder is renamed, and the
        # service runs a missing folder in its own one, CLAUDE.md and all
        folder = self.workdir.resolve()
        folder.mkdir(parents=True, exist_ok=True)
        return str(folder)

    def complete(self, request):
        system = request.system if isinstance(request.system, str) else _text(request.system or [])
        turns = [f"{m.role.upper()}:\n{_text(m.parts)}" for m in request.messages]
        prompt = "\n\n".join(([f"SYSTEM:\n{system}"] if system else []) + turns)
        try:
            # one attempt: the gateway decides what is worth retrying (a refusal never is)
            r = self.post(self.url, json={"prompt": prompt, "model": self.model, "max_retries": 1,
                                          "working_dir": self.folder()}, timeout=self.timeout)
            r.raise_for_status()
            body = r.json()
        except httpx.TransportError as e:  # the service is down or too slow: the next model
            raise LMTransportError(message=f"{self.url}: {e}", model=self.model, provider=PROVIDER) from e
        except httpx.HTTPStatusError as e:
            raise LMServerError(message=f"{self.url}: HTTP {e.response.status_code}", model=self.model, provider=PROVIDER) from e
        if not body.get("success"):
            error = f"{body.get('error')} {body.get('output') or ''}"  # the proxy puts the CLI's own report in `output`
            if REFUSAL.search(error):  # repeats on every retry, and each is billed: final, with its category
                category = (re.search(r"\[(\w+)\]", error) or [None, "no category"])[1]
                raise ModelRefused(message=f"refused by the model's safety filter ({category})", model=self.model,
                                   provider=PROVIDER)
            raise LMServerError(message=str(body.get("error"))[:300], model=self.model, provider=PROVIDER)
        return Response(id=None, model=self.model, message=Message.assistant([TextPart(body.get("output") or "")]),
                        finish_reason="stop", usage=Usage(input_tokens=0, output_tokens=0, total_tokens=0))

    def stream(self, request):
        return response_to_events(self.complete(request))

    def close(self):
        pass


class ClaudeServiceLM(dspy.BaseLM):
    def __init__(self, model: str, url: str, timeout: float, workdir: Path):
        super().__init__(model=f"{PROVIDER}/{model}", num_retries=0, engine=ClaudeServiceEngine(url, model, timeout, workdir))
