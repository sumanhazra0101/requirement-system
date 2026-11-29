-- The Guardrails hold owner (architecture-overview.md §4.10 steps 7b-7c): one row per owner role of a hold, with the
-- request (IDs and classes only) and that owner's one decision, with its comments and reasons.
CREATE TABLE app.holds (
  hold_id text NOT NULL,
  owner_role text NOT NULL,
  case_id text NOT NULL,
  round int NOT NULL,
  state text NOT NULL,               -- open | decided
  request jsonb NOT NULL,            -- guardrail.review.request
  decision jsonb,                    -- guardrail.review.decided, with the comments and reasons
  opened_at timestamptz NOT NULL DEFAULT now(),
  decided_at timestamptz,
  PRIMARY KEY (hold_id, owner_role)
);
CREATE INDEX ON app.holds (case_id);
