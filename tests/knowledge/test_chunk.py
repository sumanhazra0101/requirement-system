"""Chunking (plan Task K.4)."""
from reqagent.knowledge.chunk import chunk
from reqagent.knowledge.load import load
from reqagent.knowledge.schemas import Chunking
from tests.knowledge.helpers import DOC, PRODUCTS, write_md

WORDS = " ".join(f"word{i}" for i in range(400))  # about 3,500 characters, no sentence breaks


def parts_of(tmp_path, text=DOC):
    [(doc, record)] = load([write_md(tmp_path, text=text)], PRODUCTS)
    return doc, [p for p in record.parts if p.visibility == "visible"]


def test_chunk_size_and_overlap(tmp_path):
    doc, parts = parts_of(tmp_path, DOC.replace("Licensed per user per year [S2].", WORDS))
    long = [c for c in chunk(doc, parts, Chunking(size=500, overlap=100)) if c.locator == parts[-1].locator]
    assert long[0].text == "## Licensing"  # the heading paragraph, then the long one in overlapping pieces
    long = long[1:]
    assert len(long) >= 7 and all(len(c.text) <= 500 for c in long)
    for a, b in zip(long, long[1:]):
        assert b.text.split()[0] in a.text.split()  # each chunk starts inside the one before it
    assert all(c.token_count == len(c.text) // 4 + 1 for c in long)


def test_chunk_never_crosses_parts(tmp_path):
    doc, parts = parts_of(tmp_path)
    chunks = chunk(doc, parts, Chunking(size=1000, overlap=200))  # bigger than the whole body
    assert len(chunks) == len(parts) == 3
    for c, p in zip(chunks, parts):
        assert c.text in p.text and c.locator == p.locator
    assert [c.chunk_id for c in chunks] == ["products-sample-v1-0001", "products-sample-v1-0002", "products-sample-v1-0003"]


def test_short_part_is_one_chunk(tmp_path):
    doc, parts = parts_of(tmp_path)
    [c] = chunk(doc, parts[2:], Chunking(size=1200, overlap=150))
    assert c.text == parts[2].text and c.locator.heading_path == ["Sample product note", "Licensing"]
