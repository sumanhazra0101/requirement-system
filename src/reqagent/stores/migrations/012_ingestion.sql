-- The ingestion layer's own records (ingestion-layer-spec.md §8.2, §8.6, §8.7; plan decisions D6, D7, D9).
CREATE SEQUENCE app.case_seq;        -- case_id RC-YYYY-NNNN when a submission has none (D7, GAP-018)
CREATE SEQUENCE app.package_seq;     -- package_id pkg-YYYY-MM-DD-NNNN when a submission has none (D6)
CREATE TABLE app.ingest_packages (   -- one row per package_id: a resend is a retry and returns the finished result
  package_id text PRIMARY KEY,
  case_id text NOT NULL,
  trace_id text NOT NULL,
  status text,                       -- accepted | partial | rejected, once finished; null while being ingested
  result jsonb,                      -- manifest key, the package.ingested envelope and the rejection report
  created_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz
);
CREATE INDEX ON app.ingest_packages (case_id);
CREATE TABLE app.ingest_files (      -- files accepted into a case, so a later package's copy is skipped as a duplicate
  case_id text NOT NULL,
  artifact_id text NOT NULL,
  package_id text NOT NULL,
  file_name text NOT NULL,
  PRIMARY KEY (case_id, artifact_id)
);
CREATE TABLE app.ingest_audit (      -- one entry per rejected file (file.rejected), append-only
  audit_id bigserial PRIMARY KEY,
  case_id text NOT NULL,
  package_id text NOT NULL,
  entry jsonb NOT NULL,
  at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.ingest_audit (case_id);
