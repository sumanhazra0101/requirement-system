"""Channels and the inbox (plan Task 11.3; architecture-overview.md §4.2 step 8, §4.10 step 7b; B6, GAP-009).

Every message carries links only, never document text: the reviewer reads and decides in the review screen, under their
own sign-in (B6). The inbox (Postgres) is always on. There is no SMTP or Slack in the prototype: `email` writes an .eml
file and `slack` a JSON file to the outbox folder (var/outbox/)."""
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reqagent.core import messages as m
from reqagent.review.schemas import ChannelMessage, InboxItem

OUTBOX = Path("var/outbox")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Channels:
    def __init__(self, pool, *, outbox: Path = OUTBOX, clock=_now):
        self.pool, self.outbox, self.clock = pool, Path(outbox), clock

    def send(self, channel: m.Channel, kind: str, case_id: str, ref_id: str, links: list[str]) -> ChannelMessage:
        msg = ChannelMessage(channel=channel.type, to=channel.target, kind=kind, case_id=case_id, ref_id=ref_id, links=links,
                             sent_at=self.clock())
        name = f"{msg.sent_at:%Y%m%dT%H%M%S%f}-{ref_id}-{kind}-{channel.type}"
        if channel.type == "inbox":
            with self.pool.connection() as conn:
                conn.execute("INSERT INTO app.inbox (recipient, kind, case_id, ref_id, links, sent_at) VALUES (%s,%s,%s,%s,%s,%s)",
                             (msg.to, kind, case_id, ref_id, Jsonb(links), msg.sent_at))
        elif channel.type == "email":
            mail = EmailMessage()
            mail["To"], mail["From"] = msg.to, "reqagent@localhost"
            mail["Subject"] = f"{kind.replace('_', ' ').capitalize()}: {case_id} {ref_id}"
            mail.set_content("\n".join(links) + "\n")
            self._write(f"{name}.eml", mail.as_bytes())
        elif channel.type == "slack":
            self._write(f"{name}.json", msg.model_dump_json(indent=2).encode())
        else:
            raise ValueError(f"no channel type {channel.type!r}")
        with self.pool.connection() as conn:  # kept for the case screen ("Messages sent"); links only
            conn.execute("INSERT INTO app.channel_messages (channel, recipient, kind, case_id, ref_id, links, sent_at) "
                         "VALUES (%s,%s,%s,%s,%s,%s,%s)", (msg.channel, msg.to, kind, case_id, ref_id, Jsonb(links), msg.sent_at))
        return msg

    def _write(self, name: str, data: bytes) -> None:
        self.outbox.mkdir(parents=True, exist_ok=True)
        (self.outbox / name).write_bytes(data)

    def inbox(self, recipients: list[str]) -> list[InboxItem]:
        """Items for a person: pass their person ID and role:<role> for each of their roles."""
        with self.pool.connection() as conn:
            rows = conn.cursor(row_factory=dict_row).execute(
                "SELECT item_id, recipient, kind, case_id, ref_id, links, sent_at FROM app.inbox WHERE recipient = ANY(%s) "
                "ORDER BY item_id", (recipients,)).fetchall()
        return [InboxItem.model_validate(r) for r in rows]

    def post(self, cmd: m.GuardrailReviewRequest) -> None:
        """The Guardrails hold port (§4.10 step 7b): the class owner's channels get a link to the hold."""
        for channel in cmd.channels:
            self.send(channel, "hold", cmd.case_id, cmd.hold_id, [f"/holds/{cmd.hold_id}"])
