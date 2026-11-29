-- One row per model call the model gateway answers, live or replayed (plan Task 4.4; OB.4): what metrics read for tokens.
CREATE TABLE app.model_calls (
  call_id bigserial PRIMARY KEY,
  case_id text NOT NULL,
  run_id text,
  step text NOT NULL,                -- the model step: extract_items, organise_topics, precedent_match...
  model text,                        -- provider/model name, as config/models.yaml and .env set it
  provider text,                     -- gemini | groq | ollama_chat
  tokens_in integer NOT NULL DEFAULT 0,
  tokens_out integer NOT NULL DEFAULT 0,
  replayed boolean NOT NULL,         -- answered from a recording: no model call, no tokens
  started_at timestamptz NOT NULL,
  ended_at timestamptz NOT NULL
);
CREATE INDEX ON app.model_calls (case_id, started_at);
CREATE INDEX ON app.model_calls (run_id);
