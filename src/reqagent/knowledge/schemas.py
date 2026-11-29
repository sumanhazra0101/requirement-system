"""Knowledge base schemas (plan Task K.0; decision D33). The specs define no general knowledge base, so these are the
plan's K.0 list and nothing more. A chunk's locator is the ingestion part's own (ingestion-layer-spec.md §4), so every
chunk can be cited to one place in one file."""
from typing import Literal

from pydantic import Field, model_validator

from reqagent.capabilities.schemas import SearchRequest
from reqagent.core.envelope import Strict
from reqagent.core.schema_registry import spec_schema
from reqagent.ingestion.schemas import Classification, Locator


class Chunking(Strict):
    size: int = Field(gt=0)  # characters
    overlap: int = Field(ge=0)  # characters

    @model_validator(mode="after")
    def _overlap_below_size(self):
        if self.overlap >= self.size:
            raise ValueError("overlap must be smaller than size")
        return self


@spec_schema("reqagent.knowledge.collection/1.0", "plan Task K.0, K.1; decision D33")
class Collection(Strict):
    name: str
    description: str
    owner_role: str = Field(min_length=1)
    classification: Classification
    readers: list[str]  # agent IDs; required, and empty until someone decides
    chunking: Chunking
    embedding_model: str


@spec_schema("reqagent.knowledge.source_document/1.0", "plan Task K.0, K.2")
class SourceDocument(Strict):
    doc_id: str
    collection: str
    source_uri: str  # the object store key of the file as loaded
    sha256: str
    version: int = Field(ge=1)
    title: str
    metadata: dict = {}  # front matter other than doc_id and title: as_of, sources, summary, ...


@spec_schema("reqagent.knowledge.chunk/1.0", "plan Task K.0, K.4")
class Chunk(Strict):
    chunk_id: str
    doc_id: str
    text: str = Field(min_length=1)
    locator: Locator  # the part's page, time, cell or heading path and lines
    token_count: int = Field(ge=1)


class JobCounts(Strict):
    files: int = 0
    indexed: int = 0
    skipped: int = 0  # unchanged since the last index
    failed: int = 0
    quarantined: int = 0  # parts held back by Guardrails, never indexed
    chunks: int = 0


class JobError(Strict):
    file: str | None = None
    reason: str
    detail: str


@spec_schema("reqagent.knowledge.index_job/1.0", "plan Task K.0, K.7")
class IndexJob(Strict):
    job_id: str
    collection: str
    status: Literal["running", "done", "failed"]
    counts: JobCounts = JobCounts()
    errors: list[JobError] = []

    @model_validator(mode="after")
    def _counts_add_up(self):
        c = self.counts
        reached = c.indexed + c.skipped + c.failed
        if reached > c.files or (self.status == "done" and reached != c.files):
            raise ValueError(f"counts don't add up: {c.files} files, {reached} indexed, skipped or failed")
        return self


class IndexedDocument(Strict):
    doc_id: str
    title: str
    version: int
    chunks: int


@spec_schema("reqagent.knowledge.index_report/1.0", "plan Task K.0, K.7 (`reqagent knowledge list`)")
class IndexReport(Strict):
    collection: str
    documents: list[IndexedDocument]


@spec_schema("reqagent.knowledge.search_request/1.0", "plan Task K.8; multi-agent-layer-spec.md §4.4 R1 input")
class KnowledgeSearchRequest(SearchRequest):
    """knowledge.search(collection, query): the retrieval input, naming the collection to search."""
    call: Literal["knowledge.search"] | None = None
    collection: str
