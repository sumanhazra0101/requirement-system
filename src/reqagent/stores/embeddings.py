"""Embeddings for the vector indexes: Qwen3-Embedding-0.6B (1,024 dimensions) through Ollama's OpenAI-compatible
`/v1/embeddings` (technology selection §5). Tests use a fake embedder; a test against a running Ollama is marked `live`."""
import httpx

from reqagent.core.settings import Settings

DIMENSIONS = 1024
MODEL = "qwen3-embedding:0.6b"


class Embedder:
    def __init__(self, url: str | None = None, model: str = MODEL, timeout: float = 60.0):
        self.url = url or Settings().ollama_url
        self.model = model
        self.timeout = timeout

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        r = httpx.post(f"{self.url}/v1/embeddings", json={"model": self.model, "input": list(texts)}, timeout=self.timeout)
        r.raise_for_status()
        vectors = [d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])]
        if len(vectors) != len(texts) or any(len(v) != DIMENSIONS for v in vectors):
            raise ValueError(f"expected {len(texts)} vectors of {DIMENSIONS} dimensions from {self.model}")
        return vectors


class HashEmbedder:
    """Local stand-in when Ollama isn't available (`REQAGENT_EMBEDDINGS=hash`): each word is hashed into one of the
    1,024 dimensions, so texts sharing words are close. Keyword-level similarity only; not a semantic model."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        import hashlib
        import math
        import re

        out = []
        for text in texts:
            v = [0.0] * DIMENSIONS
            for word in re.findall(r"\w+", text.lower()):
                v[int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big") % DIMENSIONS] += 1.0
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out


def embedder(settings: Settings | None = None):
    """The embedder the settings choose: Ollama's Qwen3-Embedding (default) or the local hash stand-in."""
    settings = settings or Settings()
    return HashEmbedder() if settings.embeddings == "hash" else Embedder(settings.ollama_url)
