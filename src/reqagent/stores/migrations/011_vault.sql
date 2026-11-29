-- The token vault (ingestion-layer-spec.md §7 hop 5, plan Task 3.7): each token's real value, encrypted with the
-- Keychain's vault_key. A token is the same for the same value in every case; a row records each case it appears in.
CREATE TABLE app.vault_tokens (
  token text NOT NULL,
  case_id text NOT NULL,
  kind text NOT NULL,
  value_enc bytea NOT NULL,
  classification text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (token, case_id)
);
