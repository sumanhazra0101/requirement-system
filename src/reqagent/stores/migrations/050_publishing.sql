-- Publishing and review (plan Phase 11; architecture-overview.md §4.8, §4.9, §4.11). Files live in S3
-- (reqagent-repository, reqagent-archive, and review records in reqagent-cases); these tables hold what points to them.

-- The document repository: one row per document, one per version. A version is written once and never changed;
-- a newer one only marks the older ones superseded (status), keeping what they were (was).
CREATE TABLE app.repo_documents (
  doc_id text PRIMARY KEY,           -- brd-RC-2026-0142 (no version, D30)
  case_id text NOT NULL,
  kind text NOT NULL,
  title text NOT NULL,
  classification text NOT NULL       -- access to the repository follows it
);
CREATE INDEX ON app.repo_documents (case_id);
CREATE TABLE app.repo_versions (
  doc_id text NOT NULL REFERENCES app.repo_documents,
  version int NOT NULL,
  round int NOT NULL,
  status text NOT NULL,              -- draft | approved | closed_not_approved | superseded
  was text,                          -- the status before it was superseded
  approved_by_role text,
  approved_at timestamptz,
  published_at timestamptz NOT NULL,
  content_sha256 text NOT NULL,
  url text NOT NULL,
  files jsonb NOT NULL,              -- {"json": key, "md": key, "pdf": key} in the repository bucket
  published_by text NOT NULL,        -- svc:publisher
  PRIMARY KEY (doc_id, version)
);

-- The case archive: one row per case, claimed once; the archive is then read-only.
CREATE TABLE app.archives (
  case_id text PRIMARY KEY,
  archive_key text NOT NULL,
  final_status text NOT NULL,
  written_at timestamptz NOT NULL
);

-- The review service: each review request, and its one decision with the comments and the close reason.
CREATE TABLE app.reviews (
  review_id text PRIMARY KEY,
  case_id text NOT NULL,
  round int NOT NULL,
  state text NOT NULL,               -- open | decided | superseded
  request jsonb NOT NULL,            -- review.request: IDs and keys only
  decision jsonb,                    -- review.decided, with the comments
  opened_at timestamptz NOT NULL DEFAULT now(),
  decided_at timestamptz
);
CREATE INDEX ON app.reviews (case_id);

-- The inbox channel (always on). Items carry links only, never document text (B6).
CREATE TABLE app.inbox (
  item_id bigserial PRIMARY KEY,
  recipient text NOT NULL,           -- a person ID, or role:<role>
  kind text NOT NULL,
  case_id text NOT NULL,
  ref_id text NOT NULL,              -- review_id, revision_id or hold_id
  links jsonb NOT NULL,
  sent_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.inbox (recipient);
