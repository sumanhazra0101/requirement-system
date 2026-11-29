-- The orchestrator's memory: case, run and task records, failures with checkpoints (architecture-overview.md §4.3, §4.5),
-- the event log (every message, once), and step records (each component's input and output; content stays local).
CREATE TABLE app.cases (
  case_id text PRIMARY KEY,
  trace_id text NOT NULL,
  state text NOT NULL,
  round int NOT NULL DEFAULT 1,
  organise_lock text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.runs (
  run_id text PRIMARY KEY,
  case_id text NOT NULL REFERENCES app.cases,
  round int NOT NULL,
  started_by text NOT NULL,          -- package.ingested or revision.plan
  package_id text,
  state text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.tasks (
  task_id text PRIMARY KEY,
  run_id text NOT NULL REFERENCES app.runs,
  case_id text NOT NULL REFERENCES app.cases,
  agent text NOT NULL,
  depends_on text[] NOT NULL DEFAULT '{}',
  related_to text,
  rerun_of text,
  state text NOT NULL,
  attempts int NOT NULL DEFAULT 0,
  sent_at timestamptz,
  result_key text,
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.failures (
  failure_id bigserial PRIMARY KEY,
  case_id text NOT NULL REFERENCES app.cases,
  run_id text,
  task_id text,
  step text NOT NULL,
  reason_code text NOT NULL,
  detail text,
  checkpoint_key text,
  after_step text,
  next_step text,
  at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.events (
  seq bigserial PRIMARY KEY,
  message_id text NOT NULL UNIQUE,
  case_id text NOT NULL,
  type text NOT NULL,
  envelope jsonb NOT NULL,
  at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.events (case_id, seq);
CREATE FUNCTION app.notify_case_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM pg_notify('case_events', NEW.case_id || ':' || NEW.seq);
  RETURN NEW;
END $$;
CREATE TRIGGER events_notify AFTER INSERT ON app.events FOR EACH ROW EXECUTE FUNCTION app.notify_case_event();
CREATE TABLE app.step_io (
  step_io_id bigserial PRIMARY KEY,
  case_id text NOT NULL,
  run_id text,
  round int,
  component text NOT NULL,
  span_id text,
  input jsonb,
  output jsonb,
  checks jsonb,
  reasoning jsonb,
  status text NOT NULL,
  started_at timestamptz NOT NULL DEFAULT now(),
  ended_at timestamptz
);
CREATE INDEX ON app.step_io (case_id, component);
