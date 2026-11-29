-- The multi-agent layer's audit log (multi-agent-layer-spec.md §2.11.4; plan Task 3.6, P.10): one entry per permission
-- decision, written by the system that checked it. Append-only: the store has no update or delete.
CREATE TABLE app.agent_audit (
  audit_id bigserial PRIMARY KEY,
  at timestamptz NOT NULL,
  case_id text,
  task_id text,
  grant_id text,
  decision text NOT NULL,            -- allowed | refused
  entry jsonb NOT NULL               -- the reqagent.agent.audit_entry/1.0 document
);
CREATE INDEX ON app.agent_audit (case_id, task_id);
