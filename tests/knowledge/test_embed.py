"""Embedding (plan Task K.5). Unit tests use a fake embedder; one live test needs Ollama with Qwen3-Embedding."""
import httpx
import pytest

from reqagent.knowledge.embed import BagOfWordsEmbedder, embed
from reqagent.knowledge.schemas import Chunk
from reqagent.ingestion.schemas import TextLocator
from reqagent.stores.embeddings import MODEL, Embedder

LOC = TextLocator(heading_path=["A"], line_start=1, line_end=1)


def chunks(*texts):
    return [Chunk(chunk_id=f"d-v1-{i:04d}", doc_id="d", text=t, locator=LOC, token_count=1) for i, t in enumerate(texts, 1)]


class Counting(BagOfWordsEmbedder):
    def __init__(self, dims=1024):
        self.sent, self.dims = [], dims

    def embed(self, texts):
        self.sent.append(list(texts))
        return [v[:self.dims] for v in super().embed(texts)]


def test_dimension_1024():
    vectors = embed(chunks("Block source code.", "Warn on upload."), Counting())
    assert [len(v) for v in vectors] == [1024, 1024]
    with pytest.raises(ValueError, match="1024"):
        embed(chunks("Block source code."), Counting(dims=3))


def test_cache_hit_skips_model():
    model = Counting()
    first = embed(chunks("Block source code."), model)
    cache = {}
    embed(chunks("Block source code."), model, cache)
    model.sent.clear()
    again = embed(chunks("Block source code.", "Warn on upload.", "Warn on upload."), model, cache)
    assert model.sent == [["Warn on upload."]]  # the cached text is not sent again, the repeated one once
    assert again[0] == first[0] and again[1] == again[2]


def test_ollama_down_fails_job_with_reason(pg, ring, tmp_path):
    from tests.knowledge.test_jobs import make_jobs
    from tests.knowledge.helpers import write_md

    write_md(tmp_path)
    job = make_jobs(pg, embedder=Embedder(url="http://127.0.0.1:9", timeout=2)).run("products", tmp_path)
    assert job.status == "failed" and job.counts.indexed == 0
    [err] = job.errors
    assert err.reason == "embedder_unavailable" and "ConnectError" in err.detail


def _ollama_has_model() -> bool:
    try:
        tags = httpx.get(f"{Embedder().url}/api/tags", timeout=2).json()
    except (httpx.HTTPError, ValueError):
        return False
    return any(m["name"].startswith(MODEL) for m in tags.get("models", []))


@pytest.mark.docker
@pytest.mark.live
@pytest.mark.skipif(not _ollama_has_model(), reason=f"Ollama with {MODEL} is not running")
def test_live_ollama_embeds_1024_dimensions():
    [v] = embed(chunks("Prisma Browser blocks paste of source code into GenAI tools."), Embedder())
    assert len(v) == 1024


def test_indexing_and_search_choose_the_same_embedder(monkeypatch):
    """Chunks are found only by the embedder that indexed them (the index filters by its model)."""
    from reqagent.knowledge.embed import BagOfWordsEmbedder, configured

    monkeypatch.setenv("REQAGENT_EMBEDDINGS", "hash")
    assert isinstance(configured(), BagOfWordsEmbedder) and configured().model == "bag-of-words"
    monkeypatch.setenv("REQAGENT_EMBEDDINGS", "ollama")
    assert configured().model and not isinstance(configured(), BagOfWordsEmbedder)
