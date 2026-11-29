-- The agent_task body the context layer built; the orchestrator forwards it unchanged in agent.run and never reads it.
ALTER TABLE app.tasks ADD COLUMN agent_task jsonb;
ALTER TABLE app.tasks ADD COLUMN reason_code text;
-- Every state change of a case or run, for the UI timeline and for the conformance check that each transition happens.
CREATE TABLE app.transitions (
  transition_id bigserial PRIMARY KEY,
  entity text NOT NULL,              -- case | run
  entity_id text NOT NULL,
  from_state text,
  to_state text NOT NULL,
  at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.transitions (entity_id, transition_id);
-- LangGraph keeps its checkpoints in its own schema.
CREATE SCHEMA IF NOT EXISTS langgraph;
