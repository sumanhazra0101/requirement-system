-- The context layer's memories (context-layer-spec.md §4; plan Tasks 3.4, 3.5).
-- Case memory: durable for the life of the case. Its case record is the context layer's own, apart from the
-- orchestrator's app.cases. Parts carry both search indexes: full-text (generated tsvector, GIN) and vector (HNSW).
CREATE TABLE app.context_cases (
  case_id text PRIMARY KEY,
  record jsonb NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.case_parts (
  case_id text NOT NULL,
  part_id text NOT NULL,
  package_id text,
  source text NOT NULL,
  seq int NOT NULL,                  -- order of arrival in the case
  kind text NOT NULL,
  text text,
  model_policy text NOT NULL,
  quarantined boolean NOT NULL,
  part jsonb NOT NULL,
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(text, ''))) STORED,
  embedding vector(1024),
  index_version text,
  PRIMARY KEY (case_id, part_id)
);
CREATE INDEX ON app.case_parts USING gin (tsv);
CREATE INDEX ON app.case_parts USING hnsw (embedding vector_cosine_ops);
CREATE TABLE app.case_brief (
  case_id text PRIMARY KEY,
  brief jsonb NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE app.case_topics (
  case_id text NOT NULL,
  topic_id text NOT NULL,
  topic jsonb NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (case_id, topic_id)
);
CREATE TABLE app.case_items (        -- pass 1 items, saved with the topics
  case_id text NOT NULL,
  item_id text NOT NULL,
  item jsonb NOT NULL,
  PRIMARY KEY (case_id, item_id)
);
CREATE TABLE app.case_dispatches (
  case_id text NOT NULL,
  dispatch_id text NOT NULL,
  run_id text NOT NULL UNIQUE,       -- one dispatch per run: a resumed run returns the same one
  dispatch jsonb NOT NULL,
  PRIMARY KEY (case_id, dispatch_id)
);
CREATE TABLE app.case_tasks (        -- definition and status only; attempts and sent_at are the orchestrator's (D13)
  case_id text NOT NULL,
  task_id text NOT NULL,
  dispatch_id text NOT NULL,
  topic_id text NOT NULL,
  need_id text NOT NULL,
  need text NOT NULL,
  agent text NOT NULL,
  evidence_part_ids text[] NOT NULL,
  status text NOT NULL,
  body jsonb NOT NULL,               -- the agent_task, fetched by the orchestrator when it sends the task
  PRIMARY KEY (case_id, task_id)
);
CREATE TABLE app.case_open_questions (
  case_id text NOT NULL,
  question_id text NOT NULL,
  question jsonb NOT NULL,
  PRIMARY KEY (case_id, question_id)
);
CREATE TABLE app.case_results (
  case_id text NOT NULL,
  task_id text NOT NULL,
  result_key text NOT NULL,
  PRIMARY KEY (case_id, task_id)
);
CREATE TABLE app.case_feedback (
  case_id text NOT NULL,
  feedback_id text NOT NULL,
  review_id text NOT NULL,
  feedback jsonb NOT NULL,
  PRIMARY KEY (case_id, feedback_id)
);
CREATE TABLE app.case_approved (
  case_id text NOT NULL,
  review_id text NOT NULL,
  records jsonb NOT NULL,
  approved_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (case_id, review_id)
);
-- Working memory: the Brain's scratch space for one run, checkpointed per window, cleared at the end of the run.
CREATE TABLE app.working_windows (
  run_id text PRIMARY KEY,
  case_id text NOT NULL,
  plan jsonb NOT NULL
);
CREATE TABLE app.working_items (     -- a row per finished window: the checkpoint a resumed run starts from
  run_id text NOT NULL,
  window_id text NOT NULL,
  items jsonb NOT NULL,
  dropped int NOT NULL,
  PRIMARY KEY (run_id, window_id)
);
CREATE TABLE app.working_progress (
  run_id text PRIMARY KEY,
  case_id text NOT NULL,
  stage text NOT NULL,
  checkpoint_at timestamptz NOT NULL DEFAULT now()
);
-- Past data: approved results of earlier cases (requirements, decisions, answers), with both search indexes.
CREATE TABLE app.past_records (
  record_id text PRIMARY KEY,
  kind text NOT NULL,                -- requirement | decision | answer
  case_id text NOT NULL,
  account_id text,
  product_area text,
  text text NOT NULL,
  record jsonb NOT NULL,
  tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
  embedding vector(1024),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON app.past_records USING gin (tsv);
CREATE INDEX ON app.past_records USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON app.past_records (account_id, product_area);
