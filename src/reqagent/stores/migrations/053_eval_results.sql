-- Eval results, one row per run per agent or knowledge collection (make seed runs them; the Evals screen shows the latest).
CREATE TABLE IF NOT EXISTS app.eval_results (
  eval_id bigserial PRIMARY KEY,
  kind text NOT NULL CHECK (kind IN ('agent', 'retrieval')),
  subject text NOT NULL,               -- the agent ID, or the knowledge collection
  result text NOT NULL CHECK (result IN ('pass', 'fail', 'missing')),
  scores jsonb NOT NULL,               -- agent: the golden set's suites; retrieval: recall@k and MRR
  run_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS eval_results_latest ON app.eval_results (kind, subject, eval_id DESC);
