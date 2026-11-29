"""Retrieval evals (plan Task K.9)."""
import json
import re

from reqagent.knowledge.collections import BUILT_IN
from reqagent.knowledge.evals import GOLDEN, run, score
from tests.capabilities.fakes import ROOT
from tests.knowledge.helpers import COLLECTIONS


def test_recall_at_k_and_mrr():
    golden = [{"query": "a", "relevant": ["d1"]}, {"query": "b", "relevant": ["d2", "d3"]}, {"query": "c", "relevant": ["d4"]}]
    ranked = {"a": ["x", "d1", "d1"], "b": ["d2", "y", "d3"], "c": ["x", "y", "z"]}  # repeats count once: documents, not chunks
    s = score(golden, ranked.get, k=2)
    assert s == {"queries": 3, "k": 2, "recall_at_k": round((1 + 0.5 + 0) / 3, 4), "mrr": round((0.5 + 1 + 0) / 3, 4)}


def test_missing_golden_set_reported_not_failed(tmp_path):
    (tmp_path / "knowledge_products.jsonl").write_text(json.dumps({"query": "browser", "relevant": ["d1"]}) + "\n")
    out = run(lambda collection, query: ["d1"], COLLECTIONS, k=5, golden_dir=tmp_path)
    assert out["products"] == {"status": "scored", "queries": 1, "k": 5, "recall_at_k": 1.0, "mrr": 1.0}
    assert out["market"]["status"] == "missing" and set(out) == set(COLLECTIONS) - set(BUILT_IN)


def test_golden_sets_name_corpus_documents():
    corpus = {}
    for p in (ROOT / "data" / "knowledge").glob("*/*.md"):
        corpus[re.search(r"^doc_id: (\S+)", p.read_text(), re.M)[1]] = p.parent.name
    for name in set(COLLECTIONS) - set(BUILT_IN):
        rows = [json.loads(line) for line in (GOLDEN / f"knowledge_{name}.jsonl").read_text().splitlines()]
        assert 5 <= len(rows) <= 16
        for r in rows:
            assert set(r) == {"query", "relevant"} and r["relevant"]
            assert all(corpus.get(d) == name for d in r["relevant"]), r
