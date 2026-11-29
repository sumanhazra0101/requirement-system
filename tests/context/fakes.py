"""Fakes for the context layer's tests: an embedder, an object store, a keyring and a scripted model gateway."""
import hashlib
import math
import re

import keyring.backend


class FakeEmbedder:
    """Bag-of-words vectors: texts sharing words are near. `fixed` pins a text to a vector (for paraphrases)."""

    def __init__(self, fixed: dict[str, list[float]] | None = None):
        self.fixed = fixed or {}
        self.calls = 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [self.fixed.get(t) or self._bag(t) for t in texts]

    @staticmethod
    def _bag(text: str) -> list[float]:
        v = [0.0] * 1024
        for w in re.findall(r"\w+", text.lower()):
            v[int(hashlib.sha256(w.encode()).hexdigest(), 16) % 1024] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]


def unit(i: int) -> list[float]:
    """A unit vector along axis i."""
    v = [0.0] * 1024
    v[i] = 1.0
    return v


class MemoryObjects:
    """The object store's get/put, in memory (the real one is shared LocalStack, used by every engineer's tests)."""

    def __init__(self, objects: dict[str, bytes] | None = None):
        self.objects = dict(objects or {})

    def get(self, key: str) -> bytes:
        return self.objects[key]

    def put(self, key: str, data: bytes, **_) -> str:
        self.objects[key] = data
        return hashlib.sha256(data).hexdigest()

    def exists(self, key: str) -> bool:
        return key in self.objects


class MemoryKeyring(keyring.backend.KeyringBackend):
    priority = 1

    def __init__(self, secrets: dict[tuple[str, str], str] | None = None):
        super().__init__()
        self.secrets = dict(secrets or {})

    def get_password(self, service, username):
        return self.secrets.get((service, username))

    def set_password(self, service, username, password):
        self.secrets[(service, username)] = password

    def delete_password(self, service, username):
        self.secrets.pop((service, username), None)


class ScriptedGateway:
    """Stands in for the model gateway: answers each step from a script, in order. A script entry is a dict of
    outputs, an exception to raise, or a callable(inputs) returning either. Every call is recorded."""

    def __init__(self, script: dict):
        self.script = {k: list(v) if isinstance(v, list) else v for k, v in script.items()}
        self.calls: list[dict] = []

    def run(self, module, inputs, *, step, case_id, run_id=None, part_policies=()):
        key = inputs["window"]["window_id"] if step == "extract_items" else step
        self.calls.append({"step": step, "key": key, "inputs": inputs, "part_policies": list(part_policies)})
        entry = self.script[key]
        answer = entry.pop(0) if isinstance(entry, list) else entry
        if callable(answer):
            answer = answer(inputs)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    def keys(self, step=None):
        return [c["key"] for c in self.calls if step is None or c["step"] == step]

