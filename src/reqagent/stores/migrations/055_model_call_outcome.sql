-- Each model call's outcome, so model evals count failures and refusals, not only answers.
ALTER TABLE app.model_calls ADD COLUMN IF NOT EXISTS outcome text NOT NULL DEFAULT 'answered';  -- answered | replayed | failed | refused
ALTER TABLE app.model_calls ADD COLUMN IF NOT EXISTS detail text;                                -- why it failed, for a failed call
UPDATE app.model_calls SET outcome = 'replayed' WHERE replayed AND outcome = 'answered';
