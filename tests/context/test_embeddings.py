"""Embeddings through Ollama (plan Task 3.5). Needs `ollama serve` with qwen3-embedding:0.6b pulled."""
import os

import pytest

from reqagent.stores.embeddings import DIMENSIONS, Embedder


@pytest.mark.live
@pytest.mark.skipif(os.environ.get("REQAGENT_LIVE") != "1", reason="needs Ollama with qwen3-embedding:0.6b: set REQAGENT_LIVE=1")
def test_qwen3_embedding_through_ollama():
    a, b, c = Embedder().embed(["Block uploads of source code", "Stop source code uploads", "Discount above 20 percent"])
    dot = lambda x, y: sum(p * q for p, q in zip(x, y))  # noqa: E731
    assert len(a) == DIMENSIONS and dot(a, b) > dot(a, c)


def test_embedder_asks_ollama_for_every_text(monkeypatch):
    seen = {}

    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [{"index": 1, "embedding": [0.0] * DIMENSIONS}, {"index": 0, "embedding": [1.0] * DIMENSIONS}]}

    monkeypatch.setattr("httpx.post", lambda url, json, timeout: seen.update(url=url, body=json) or Reply())
    vectors = Embedder(url="http://ollama:11434").embed(["a", "b"])
    assert seen == {"url": "http://ollama:11434/v1/embeddings", "body": {"model": "qwen3-embedding:0.6b", "input": ["a", "b"]}}
    assert vectors[0][0] == 1.0 and vectors[1][0] == 0.0  # ordered by index
    assert Embedder().embed([]) == []
