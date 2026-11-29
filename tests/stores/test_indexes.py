"""The case index and the past data index: Postgres full-text and pgvector (plan Task 3.5)."""
import random
from datetime import datetime, timezone

from reqagent.context import schemas as s
from reqagent.stores import db
from reqagent.stores.case_memory import CaseMemory
from reqagent.stores.indexes import CaseIndex, PastDataIndex
from reqagent.stores.past_data import PastData
from tests.conftest import TEST_DB
from tests.context.fakes import FakeEmbedder, unit

AT = datetime(2026, 7, 1, tzinfo=timezone.utc)


def req(n, text, account="crm-acc-00731", area="GenAI DLP"):
    return s.PastRequirement(record_id=f"RC-2026-0098:FR-{n:02d}", req_id=f"FR-{n:02d}", statement=text, case_id="RC-2026-0098",
                             review_id="rev-1", account_id=account, product_area=area, approved_at=AT)


def part(pid, text):
    return s.StoredPart(part_id=pid, kind="text", source="slack.json", text=text, llm_content=[{"type": "text", "text": text}])


def test_keyword_finds_exact_term(pg):
    pd = PastData(pg, FakeEmbedder())
    for i, t in enumerate(["Block uploads tracked in DLP-482.", "Warn contractors before upload.", "Discounts need approval."]):
        pd.add_requirement(req(i, t))
    hits = PastDataIndex(pg, FakeEmbedder()).keyword("DLP-482", {}, 5)
    assert [h["record_id"] for h in hits] == ["RC-2026-0098:FR-00"] and hits[0]["score"] > 0


def test_vector_finds_paraphrase(pg):
    """No shared words: only the vectors relate the query to the record."""
    emb = FakeEmbedder({"Stop source code leaving through GenAI uploads.": unit(1), "Discounts need approval.": unit(2),
                        "prevent programs being sent to chatbots": unit(1)})
    pd = PastData(pg, emb)
    pd.add_requirement(req(1, "Stop source code leaving through GenAI uploads."))
    pd.add_requirement(req(2, "Discounts need approval."))
    idx = PastDataIndex(pg, emb)
    assert idx.keyword("prevent programs being sent to chatbots", {}, 5) == []
    assert idx.vector("prevent programs being sent to chatbots", {}, 1)[0]["record_id"] == "RC-2026-0098:FR-01"


def test_filters_by_account_and_product_area(pg):
    pd = PastData(pg, FakeEmbedder())
    pd.add_requirement(req(1, "Block uploads.", account="crm-acc-00731"))
    pd.add_requirement(req(2, "Block uploads.", account="crm-acc-00999"))
    pd.add_requirement(req(3, "Block uploads.", area="Email DLP"))
    idx = PastDataIndex(pg, FakeEmbedder())
    only = {"account_id": "crm-acc-00731", "product_area": "GenAI DLP", "kind": "requirement"}
    assert [h["record_id"] for h in idx.keyword("block", only, 5)] == ["RC-2026-0098:FR-01"]
    assert [h["record_id"] for h in idx.vector("block uploads", only, 5)] == ["RC-2026-0098:FR-01"]


def test_filtered_vector_search_returns_k(pg):
    """With a selective filter, HNSW alone returns only the matches among its ef_search candidates; iterative scan
    keeps going until it has k. The pool forces the HNSW path (a small table would otherwise be scanned in full)."""
    rng = random.Random(7)
    texts = [f"Requirement {i}." for i in range(200)] + ["query"]
    emb = FakeEmbedder({t: [rng.gauss(0, 1) for _ in range(1024)] for t in texts})  # distinct vectors: a sound HNSW graph
    pd = PastData(pg, emb)
    for i in range(200):
        pd.add_requirement(req(i, f"Requirement {i}.").model_copy(update={"case_id": "RC-2026-0098" if i % 67 == 0 else "RC-2026-0001"}))
    hnsw_only = db.open_pool(TEST_DB + "?options=-c%20enable_seqscan%3Doff%20-c%20hnsw.ef_search%3D10")
    try:
        hits = PastDataIndex(hnsw_only, emb).vector("query", {"case_id": "RC-2026-0098"}, 3)
    finally:
        hnsw_only.close()
    assert len(hits) == 3


def test_case_and_past_indexes_are_separate(pg):
    emb = FakeEmbedder()
    CaseMemory(pg, emb).put_parts("RC-2026-0142", "pkg-1", [part("part_77ad31f0_e1_0094", "DLP-482 is only about file uploads")])
    PastData(pg, emb).add_requirement(req(1, "Block uploads tracked in DLP-482."))
    case_hits = CaseIndex(pg, emb).keyword("DLP-482", {"case_id": "RC-2026-0142"}, 5)
    past_hits = PastDataIndex(pg, emb).keyword("DLP-482", {}, 5)
    assert [h["part_id"] for h in case_hits] == ["part_77ad31f0_e1_0094"]
    assert [h["record_id"] for h in past_hits] == ["RC-2026-0098:FR-01"]
    assert CaseIndex(pg, emb).vector("file uploads", {"case_id": "RC-2026-0142"}, 5)[0]["part_id"] == "part_77ad31f0_e1_0094"
