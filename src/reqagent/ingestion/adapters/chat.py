"""Chat export adapter: Slack or Teams JSON (ingestion-layer-spec.md §3, §4, §5). One block per message, with channel,
message ID, thread, author and time. Deleted messages keep a marker; reactions are counted, not turned into parts.
A shared file is not in the export, so it becomes an `unparsed` block naming it."""
import json
from datetime import datetime, timezone
from pathlib import PurePosixPath

from reqagent.ingestion.adapters import reject
from reqagent.ingestion.adapters.email import html_text
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, ChatLocator, Media

VERSION = "1.0.0"
NAME = f"chat_export@{VERSION}"
DELETED = {"tombstone", "message_deleted"}


def _slack(m: dict) -> dict:
    ts = str(m["ts"])
    author = m.get("user_name") or (m.get("user_profile") or {}).get("real_name") or m.get("user")
    thread = m.get("thread_ts") if m.get("thread_ts") not in (None, ts) else None
    text = "[message deleted]" if m.get("subtype") in DELETED else m.get("text", "")
    return {"id": ts, "thread": thread, "author": author, "text": text, "files": m.get("files") or [],
            "sent_at": datetime.fromtimestamp(float(ts), timezone.utc), "reactions": sum(r.get("count", 1) for r in m.get("reactions") or [])}


def _teams(m: dict) -> dict:
    user = ((m.get("from") or {}).get("user") or {}).get("displayName")
    deleted = m.get("deletedDateTime") is not None
    content = (m.get("body") or {}).get("content") or ""
    return {"id": str(m["id"]), "thread": m.get("replyToId"), "author": user, "files": m.get("attachments") or [],
            "text": "[message deleted]" if deleted else html_text(content), "sent_at": m.get("createdDateTime"),
            "reactions": len(m.get("reactions") or [])}


def run(data: bytes, item, settings) -> AdapterResult:
    obj = json.loads(data)
    channel = PurePosixPath(item.file_name).stem
    msgs = obj
    if isinstance(obj, dict):
        channel, msgs = obj.get("channel") or channel, obj.get("messages")
    if not isinstance(msgs, list) or not msgs or not all(isinstance(m, dict) for m in msgs):
        return reject(item, "unsafe_content", "does not match the Slack or Teams export schema", NAME)
    if all("ts" in m and "text" in m for m in msgs):
        read = _slack
    elif all("id" in m and "body" in m for m in msgs):
        read = _teams
    else:
        return reject(item, "unsafe_content", "does not match the Slack or Teams export schema", NAME)
    blocks, reactions = [], 0
    for raw in msgs:
        m = read(raw)
        reactions += m["reactions"]
        loc = ChatLocator(channel=channel, message_id=m["id"], thread_id=m["thread"], author=m["author"], sent_at=m["sent_at"])
        blocks.append(Block(block_no=len(blocks) + 1, kind="text", text=m["text"], locator=loc, confidence=1.0))
        for fl in m["files"]:
            name = fl.get("name") or fl.get("title") or "shared file"
            blocks.append(Block(block_no=len(blocks) + 1, kind="unparsed", text=None, locator=loc,
                                media=Media(ref=f"shared:{name}", mime=fl.get("mimetype") or fl.get("contentType") or "application/octet-stream")))
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="parser", quality={"reactions": reactions},
                         coverage=AdapterCoverage(unit="messages", expected=len(msgs), covered=len(msgs)), blocks=blocks)
