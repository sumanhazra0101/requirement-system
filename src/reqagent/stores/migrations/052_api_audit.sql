-- Who did what through the API, to which ID (IDs only, never content). Created here, once, like every other table;
-- creating it when the API starts raced when two API processes started at the same moment.
CREATE TABLE IF NOT EXISTS app.api_audit (
  audit_id bigserial PRIMARY KEY,
  at timestamptz NOT NULL DEFAULT now(),
  person_id text NOT NULL,
  action text NOT NULL,
  target text NOT NULL
);
