-- The orchestrator keeps no content: agent_task bodies stay with the context layer, which built them.
ALTER TABLE app.tasks DROP COLUMN agent_task;
-- Replays and duplicates are found by a full-length key; message_id keeps the spec's short display format.
ALTER TABLE app.events ADD COLUMN idem_key text;
UPDATE app.events SET idem_key = message_id;
ALTER TABLE app.events ALTER COLUMN idem_key SET NOT NULL;
ALTER TABLE app.events ADD CONSTRAINT events_idem_key_key UNIQUE (idem_key);
ALTER TABLE app.events DROP CONSTRAINT events_message_id_key;
CREATE INDEX ON app.events (message_id);
-- A failure is recorded once, even when the step that found it runs again after a crash.
ALTER TABLE app.failures ADD COLUMN failure_key text UNIQUE;
