-- The multi-agent layer's records (plan §6; Tasks 3.6, 4.2): access grants and their revocations (GAP-002), and the
-- agent registry: every definition version with its approval, and which agents are paused (GAP-021).
CREATE TABLE app.grants (
  grant_id text PRIMARY KEY,
  subject text NOT NULL,
  case_id text NOT NULL,
  task_id text NOT NULL,
  token text NOT NULL,               -- the signed grant; never put in a prompt, a result or a log
  grant_doc jsonb NOT NULL,
  expires_at timestamptz NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.grants (case_id, task_id);
CREATE TABLE app.revoked_grants (
  grant_id text PRIMARY KEY REFERENCES app.grants,
  reason text,
  revoked_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.agent_registry (
  agent_id text NOT NULL,
  version text NOT NULL,
  agent_class text NOT NULL,         -- module:Class of the Agent subclass that runs the definition
  definition jsonb NOT NULL,
  status text NOT NULL,              -- proposed | active | retired
  proposed_by text NOT NULL,
  approved_by text,
  eval_report jsonb,
  proposed_at timestamptz NOT NULL DEFAULT now(),
  approved_at timestamptz,
  PRIMARY KEY (agent_id, version)
);
CREATE TABLE app.agent_paused (
  agent_id text PRIMARY KEY,
  paused_by text NOT NULL,
  reason text,
  paused_at timestamptz NOT NULL DEFAULT now()
);
