-- Metadata of every stored object (plan §6 `objects`, Task 3.2). The bytes live in S3 (LocalStack), which keeps no data
-- across restarts, so this table is also how lost objects are found.
CREATE TABLE app.objects (
  key text PRIMARY KEY,              -- as the specs write it: s3://<bucket>/..., case/... or archive/...
  sha256 text NOT NULL,
  size_bytes bigint NOT NULL,
  content_type text NOT NULL,
  area text NOT NULL,                -- the bucket
  write_once boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.objects (area);
