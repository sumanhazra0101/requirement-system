"""Retrieval evals (plan Task K.9). A golden query set per collection, evals/golden/knowledge_<collection>.jsonl, one
{"query", "relevant": [doc_id, ...]} per line, scored with recall@k and MRR. Relevance is per document, since chunk IDs
change with each version. The search is the retrieval pipeline's own first stages: the query builder, the keyword and
vector retrievers and the reciprocal rank fusion merge (multi-agent-layer-spec.md §4.4 R1-R4). A collection without a
golden set is reported as missing, not failed.

    uv run python -m reqagent.knowledge.evals [--fake-embedder] [--k 5]"""
import json
import sys
from pathlib import Path

from reqagent.capabilities.retrieval import merge, query_builder
from reqagent.capabilities.schemas import Candidates
from reqagent.knowledge.collections import BUILT_IN, ROOT
from reqagent.knowledge.schemas import KnowledgeSearchRequest

GOLDEN = ROOT / "evals" / "golden"


def score(golden: list[dict], search, k: int) -> dict:
    """search(query) -> document IDs, best first."""
    recall, rr = [], []
    for g in golden:
        ranked = list(dict.fromkeys(search(g["query"])))[:k]
        relevant = set(g["relevant"])
        recall.append(len(relevant & set(ranked)) / len(relevant))
        rr.append(next((1 / n for n, d in enumerate(ranked, 1) if d in relevant), 0.0))
    return {"queries": len(golden), "k": k, "recall_at_k": round(sum(recall) / len(golden), 4), "mrr": round(sum(rr) / len(golden), 4)}


def run(search, collections: dict, *, k: int = 5, golden_dir: Path = GOLDEN) -> dict[str, dict]:
    """search(collection, query) -> document IDs, best first. One result per collection this pipeline fills."""
    out = {}
    for name in sorted(set(collections) - set(BUILT_IN)):
        path = Path(golden_dir) / f"knowledge_{name}.jsonl"
        if not path.exists():
            out[name] = {"status": "missing", "golden": str(path)}
            continue
        golden = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        out[name] = {"status": "scored", **score(golden, lambda q: search(name, q), k)}
    return out


def pipeline_search(index, *, keyword_only: bool = False):
    """The document IDs of R1-R4's merged candidates for a query."""
    def search(collection: str, query: str) -> list[str]:
        q = query_builder(KnowledgeSearchRequest(collection=collection, query_text=query), "", "knowledge.search")
        scope = {"collection": collection}
        kw = index.keyword(" or ".join(q.keyword_query), scope, q.candidates_per_retriever) if q.keyword_query else []
        vec = [] if keyword_only else index.vector(q.semantic_query, scope, q.candidates_per_retriever)
        doc_of = {r["chunk_id"]: r["doc_id"] for r in kw + vec}
        cands = lambda rows: Candidates(candidates=[{"doc_id": r["chunk_id"], "score": r["score"]} for r in rows], total=len(rows))  # noqa: E731
        return [doc_of[m.doc_id] for m in merge(cands(kw), cands(vec)).merged]
    return search


def main(argv: list[str]) -> int:
    from reqagent.core.settings import Settings
    from reqagent.knowledge.collections import load_collections
    from reqagent.knowledge.embed import BagOfWordsEmbedder
    from reqagent.knowledge.store import KnowledgeIndex
    from reqagent.stores import db
    from reqagent.stores.embeddings import Embedder

    k = int(argv[argv.index("--k") + 1]) if "--k" in argv else 5
    collections = load_collections()
    embedder = BagOfWordsEmbedder() if "--fake-embedder" in argv else Embedder()
    pool = db.open_pool(Settings().database_url)
    try:
        index = KnowledgeIndex(pool, embedder, collections)
        report = {"embedder": embedder.model,
                  "keyword_only": run(pipeline_search(index, keyword_only=True), collections, k=k),
                  "keyword_and_vector": run(pipeline_search(index), collections, k=k)}
    finally:
        pool.close()
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
