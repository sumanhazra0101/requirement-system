"""Knowledge base end to end (plan Task K.11): a corpus folder is indexed, an agent given read access searches it while
running a case, and the result carries a citable locator. The BRD citation of a knowledge chunk and the case source
viewer are not built yet, so the test stops at the cited search result."""
from reqagent.ingestion.schemas import TextLocator
from reqagent.knowledge.embed import BagOfWordsEmbedder
from reqagent.knowledge.store import KnowledgeIndex
from tests.capabilities.fakes import CASE, ROOT, MemoryObjects
from tests.knowledge.test_jobs import make_jobs
from tests.knowledge.test_search import readable, search


def test_knowledge_end_to_end(pg, ring, cedar):
    objects = MemoryObjects()
    job = make_jobs(pg, objects=objects).run("products", ROOT / "data" / "knowledge" / "products")
    assert job.status == "done" and job.counts.indexed == job.counts.files == 10 and job.counts.chunks > 50
    index = KnowledgeIndex(pg, BagOfWordsEmbedder(), readable("products", readers=["precedent"]))
    r = search(index, cedar, agent="precedent", query_text="block paste of sensitive data into GenAI prompts in the browser", k=5)
    assert r.status == "ok", r.error
    hits = r.output["results"]
    assert hits and all(h["ref"].startswith("knowledge:products/products-") for h in hits)
    top = hits[0]
    _, doc_id, _, chunk_id = top["ref"].split(":", 1)[1].split("/")
    with pg.connection() as conn:
        text, source_uri, title = conn.execute("""SELECT c.text, d.source_uri, d.title FROM app.knowledge_chunks c
                                                  JOIN app.knowledge_documents d USING (doc_id) WHERE c.chunk_id = %s""",
                                               (chunk_id,)).fetchone()
    assert top["text"] == text and top["fields"]["title"] == title  # the exact text, citable to document and section
    loc = TextLocator.model_validate(top["fields"]["locator"])
    assert loc.heading_path and loc.line_start <= loc.line_end
    assert objects.get(source_uri).decode().splitlines()[loc.line_start - 1].strip() != ""  # the locator opens the file
    assert all(s["id"] in top["text"] for s in top["fields"]["sources"])  # the sources the chunk cites, by its [S#] tags
    assert CASE == "RC-2026-0142"
