-- Output evals: a case's results scored against its answer key (dataset/answer_key/<case_id>.yaml).
ALTER TABLE app.eval_results DROP CONSTRAINT IF EXISTS eval_results_kind_check;
ALTER TABLE app.eval_results ADD CONSTRAINT eval_results_kind_check CHECK (kind IN ('agent', 'retrieval', 'output'));
