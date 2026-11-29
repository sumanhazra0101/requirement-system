"""Embedding (plan Task K.5): stores.embeddings' Embedder (Qwen3-Embedding-0.6B through the local Ollama, 1,024
dimensions), in batches, cached by the SHA-256 of the chunk text. Embeddings are local: no content leaves the machine.
An embedder that can't be reached raises EmbedderUnavailable, which fails the index job with that reason."""
import hashlib
import math
import re

import httpx

from reqagent.knowledge.schemas import Chunk
from reqagent.stores.embeddings import DIMENSIONS

BATCH = 32


class EmbedderUnavailable(RuntimeError):
    pass


class BagOfWordsEmbedder:
    """An offline stand-in for when Ollama can't run the model: hashed bag-of-words vectors, so its scores are lexical
    overlap, not meaning. Tests use it, and `reqagent knowledge index --fake-embedder`."""
    model = "bag-of-words"

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            v = [0.0] * DIMENSIONS
            for w in re.findall(r"\w+", text.lower()):
                v[int(hashlib.sha256(w.encode()).hexdigest(), 16) % DIMENSIONS] += 1.0
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out


def configured(model: str | None = None):
    """The embedder the settings choose, for indexing and for search alike: the index only finds chunks embedded by
    the same model. REQAGENT_EMBEDDINGS=hash picks the offline stand-in."""
    from reqagent.core.settings import Settings
    from reqagent.stores.embeddings import Embedder

    return BagOfWordsEmbedder() if Settings().embeddings == "hash" else Embedder(model=model) if model else Embedder()


def text_sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def embed(chunks: list[Chunk], embedder, cache: dict[str, list[float]] | None = None) -> list[list[float]]:
    """One vector per chunk. `cache` maps text SHA-256 -> vector; a hit is never sent to the model, and new vectors
    are added to it."""
    cache = {} if cache is None else cache
    texts = {text_sha(c.text): c.text for c in chunks}
    todo = [h for h in texts if h not in cache]
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        try:
            vectors = embedder.embed([texts[h] for h in batch])
        except (httpx.HTTPError, OSError) as e:
            raise EmbedderUnavailable(f"{getattr(embedder, 'model', 'embedder')}: {type(e).__name__}: {e}") from None
        if len(vectors) != len(batch) or any(len(v) != DIMENSIONS for v in vectors):
            raise ValueError(f"expected {len(batch)} vectors of {DIMENSIONS} dimensions")
        cache.update(zip(batch, vectors))
    return [cache[text_sha(c.text)] for c in chunks]
