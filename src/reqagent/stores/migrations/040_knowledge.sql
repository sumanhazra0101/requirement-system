-- The knowledge base (plan Phase K, Task K.6; decision D33): documents, their chunks with both search indexes
-- (full-text: generated tsvector, GIN; vector: pgvector HNSW), and index jobs. Re-indexing a changed document replaces
-- its chunks in one transaction; deleting a document removes its chunks.
CREATE TABLE app.knowledge_documents (
  doc_id text PRIMARY KEY,
  collection text NOT NULL,
  source_uri text NOT NULL,
  sha256 text NOT NULL,
  version int NOT NULL,
  title text NOT NULL,
  metadata jsonb NOT NULL,
  job_id text NOT NULL,              -- the index job that stored this version, so a resumed job knows its own work
  indexed_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.knowledge_documents (collection);
CREATE TABLE app.knowledge_chunks (
  chunk_id text PRIMARY KEY,
  doc_id text NOT NULL REFERENCES app.knowledge_documents ON DELETE CASCADE,
  collection text NOT NULL,
  seq int NOT NULL,
  text text NOT NULL,
  locator jsonb NOT NULL,
  token_count int NOT NULL,
  text_sha256 text NOT NULL,         -- the embedding cache key
  embedding_model text NOT NULL,
  embedding vector(1024) NOT NULL,
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED
);
CREATE INDEX ON app.knowledge_chunks (doc_id);
CREATE INDEX ON app.knowledge_chunks (embedding_model, text_sha256);
CREATE INDEX knowledge_chunks_tsv ON app.knowledge_chunks USING gin (tsv);
CREATE INDEX knowledge_chunks_embedding ON app.knowledge_chunks USING hnsw (embedding vector_cosine_ops);
CREATE TABLE app.knowledge_jobs (
  job_id text PRIMARY KEY,
  collection text NOT NULL,
  folder text NOT NULL,
  status text NOT NULL,              -- running | done | failed
  job jsonb NOT NULL,                -- the IndexJob: counts and errors
  started_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.knowledge_jobs (collection, folder, status);
