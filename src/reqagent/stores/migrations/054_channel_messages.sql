-- Every message a channel sent (inbox, email, Slack), links only: what the case screen shows as "Messages sent".
CREATE TABLE IF NOT EXISTS app.channel_messages (
  message_id bigserial PRIMARY KEY,
  channel text NOT NULL,     -- inbox | email | slack
  recipient text NOT NULL,   -- a person ID, role:<role>, or a Slack channel
  kind text NOT NULL,        -- review_request, approved, review_closed, revision_plan, hold
  case_id text NOT NULL,
  ref_id text NOT NULL,
  links jsonb NOT NULL,
  sent_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS channel_messages_case ON app.channel_messages (case_id, message_id);
