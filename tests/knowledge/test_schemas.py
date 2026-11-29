"""Knowledge schemas (plan Task K.0)."""
import pytest
from pydantic import ValidationError

from reqagent.ingestion.schemas import TextLocator
from reqagent.knowledge.schemas import Chunk, Collection, IndexJob

COLLECTION = {"name": "products", "description": "Product documentation", "owner_role": "config_maintainer",
              "classification": "public", "readers": [], "chunking": {"size": 1200, "overlap": 150},
              "embedding_model": "qwen3-embedding:0.6b"}


def test_collection_needs_owner_and_readers():
    assert Collection.model_validate(COLLECTION).readers == []
    for missing in ("owner_role", "readers"):
        with pytest.raises(ValidationError):
            Collection.model_validate({k: v for k, v in COLLECTION.items() if k != missing})
    with pytest.raises(ValidationError):
        Collection.model_validate(COLLECTION | {"chunking": {"size": 100, "overlap": 100}})


def test_chunk_keeps_its_locator():
    locator = TextLocator(heading_path=["EU AI Act", "Application timeline"], line_start=40, line_end=52)
    chunk = Chunk(chunk_id="compliance-eu-ai-act-v1-0003", doc_id="compliance-eu-ai-act", text="High-risk obligations [S3].",
                  locator=locator, token_count=7)
    again = Chunk.model_validate_json(chunk.model_dump_json())
    assert again.locator == locator and isinstance(again.locator, TextLocator)


def test_job_counts_add_up():
    done = {"job_id": "kjob-1", "collection": "products", "status": "done"}
    IndexJob.model_validate(done | {"counts": {"files": 3, "indexed": 1, "skipped": 1, "failed": 1}})
    with pytest.raises(ValidationError):
        IndexJob.model_validate(done | {"counts": {"files": 3, "indexed": 1, "skipped": 1}})
    # a running or failed job may not have reached every file yet, but never counts more than it has
    IndexJob.model_validate(done | {"status": "failed", "counts": {"files": 3, "indexed": 1}})
    with pytest.raises(ValidationError):
        IndexJob.model_validate(done | {"status": "running", "counts": {"files": 1, "indexed": 2}})
