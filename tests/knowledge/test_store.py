"""Store and index (plan Task K.6)."""
import pytest

from reqagent.ingestion.schemas import TextLocator
from reqagent.knowledge.embed import BagOfWordsEmbedder
from reqagent.knowledge.schemas import Chunk, SourceDocument
from reqagent.knowledge.store import KEYWORD_SQL, VECTOR_SQL, KnowledgeIndex, KnowledgeStore
from tests.knowledge.helpers import COLLECTIONS

EMB = BagOfWordsEmbedder()
LOC = TextLocator(heading_path=["Note", "Browser controls"], line_start=5, line_end=9)


def doc(version=1, collection="products", doc_id="products-sample"):
    return SourceDocument(doc_id=doc_id, collection=collection, source_uri=f"s3://reqagent-knowledge/{collection}/{version}/a.md",
                          sha256=f"sha-{version}", version=version, title="Sample note",
                          metadata={"as_of": "2026-10-01", "classification": "public",
                                    "sources": [{"id": "S1", "title": "Admin guide"}, {"id": "S2", "title": "Datasheet"}]})


def chunks(d, *texts):
    return [Chunk(chunk_id=f"{d.doc_id}-v{d.version}-{i:04d}", doc_id=d.doc_id, text=t, locator=LOC, token_count=len(t) // 4 + 1)
            for i, t in enumerate(texts, 1)]


def put(store, d, *texts):
    cs = chunks(d, *texts)
    store.replace(d, cs, EMB.embed([c.text for c in cs]), model=EMB.model, job_id="kjob-1")
    return cs


def ids(pg):
    with pg.connection() as conn:
        return [r[0] for r in conn.execute("SELECT chunk_id FROM app.knowledge_chunks ORDER BY chunk_id")]


def test_reindex_replaces_chunks_atomically(pg):
    store = KnowledgeStore(pg)
    put(store, doc(1), "Prisma Browser blocks paste [S1].", "Warn before upload [S2].", "Licensed per user.")
    v2 = doc(2)
    cs = chunks(v2, "Blocks paste of code [S1].", "Licensed per seat.")
    with pytest.raises(Exception):
        store.replace(v2, cs, [EMB.embed(["x"])[0], [0.0] * 3], model=EMB.model, job_id="kjob-2")  # the second vector is bad
    assert ids(pg) == ["products-sample-v1-0001", "products-sample-v1-0002", "products-sample-v1-0003"]
    assert store.known("products") == {"products-sample": ("sha-1", 1)}
    store.replace(v2, cs, EMB.embed([c.text for c in cs]), model=EMB.model, job_id="kjob-2")
    assert ids(pg) == ["products-sample-v2-0001", "products-sample-v2-0002"]
    assert store.known("products") == {"products-sample": ("sha-2", 2)}


def test_delete_removes_chunks(pg):
    store = KnowledgeStore(pg)
    put(store, doc(1), "Prisma Browser blocks paste [S1].")
    put(store, doc(1, doc_id="products-other"), "Other text.")
    assert store.delete("products-sample") is True and store.delete("products-sample") is False
    assert ids(pg) == ["products-other-v1-0001"] and set(store.known("products")) == {"products-other"}


def test_vector_and_keyword_indexes_used(pg):
    store = KnowledgeStore(pg)
    put(store, doc(1), "Prisma Browser blocks paste of source code [S1].", "Licensed per user per year [S2].")
    put(store, doc(1, collection="market", doc_id="market-x"), "Prisma Browser market share.")
    index = KnowledgeIndex(pg, EMB, COLLECTIONS)
    [hit] = index.keyword("paste source code", {"collection": "products"}, 5)
    assert hit["chunk_id"] == "products-sample-v1-0001" and hit["score"] > 0
    assert hit["locator"] == LOC.model_dump() and hit["title"] == "Sample note" and hit["as_of"] == "2026-10-01"
    assert hit["sources"] == [{"id": "S1", "title": "Admin guide"}]  # only the sources this chunk cites
    vec = index.vector("blocks paste of source code", {"collection": "products"}, 5)
    assert vec[0]["chunk_id"] == "products-sample-v1-0001" and {h["collection"] for h in vec} == {"products"}
    with pytest.raises(ValueError):
        index.keyword("x", {"case_id": "RC-1"}, 5)
    with pg.connection() as conn:
        conn.execute("SET enable_seqscan = off")
        plan = lambda sql, args: "\n".join(r[0] for r in conn.execute("EXPLAIN " + sql, args))  # noqa: E731
        assert "knowledge_chunks_tsv" in plan(KEYWORD_SQL, ["paste", "products", 5])
        v = "[" + ",".join(["0.03125"] * 1024) + "]"
        assert "knowledge_chunks_embedding" in plan(VECTOR_SQL, [v, "products", EMB.model, v, 5])
