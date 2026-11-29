"""The live stream of a case: one server-sent event per event-log entry and per step record, as
{seq or step_io_id, type, component, status, at}. It wakes on Postgres `NOTIFY case_events`, and looks for new step
records (which notify nothing) every `poll` seconds. The event ID `<seq>.<step_io_id>` is the cursor a reconnecting
browser sends back as Last-Event-ID. IDs and statuses only: no envelope body, no step input or output."""
import asyncio
import json

import psycopg
from psycopg.rows import dict_row

from reqagent.api.flow import STATUS, summary
from reqagent.stores import records as rec


def parse_cursor(cursor: str | None) -> tuple[int, int]:
    try:
        seq, step = (cursor or "0.0").split(".")
        return int(seq), int(step)
    except ValueError:
        return 0, 0


def backlog(pool, case_id: str, seq: int, step: int) -> list[dict]:
    """What happened after the cursor, events and step records merged in time order."""
    agents = {t["task_id"]: t["agent"] for t in rec.tasks_for_case(pool, case_id)}
    items = []
    for e in rec.events_since(pool, case_id, seq):
        body = e["envelope"].get("body", {})
        items.append((e["at"], 0, e["seq"], {"seq": e["seq"], **summary(e["type"], body, agent=body.get("agent") or agents.get(body.get("task_id"))),
                                             "at": e["at"].isoformat()}))
    with pool.connection() as conn:
        rows = conn.cursor(row_factory=dict_row).execute(
            "SELECT step_io_id, component, status, started_at FROM app.step_io WHERE case_id = %s AND step_io_id > %s ORDER BY step_io_id",
            (case_id, step)).fetchall()
    for r in rows:
        items.append((r["started_at"], 1, r["step_io_id"], {"step_io_id": r["step_io_id"], "type": "step", "component": r["component"],
                                                            "status": STATUS.get(r["status"], "done"), "at": r["started_at"].isoformat()}))
    return [i[3] for i in sorted(items, key=lambda i: i[:3])]


async def stream(pool, case_id: str, cursor: str | None = "", *, poll: float = 2.0, once: bool = False, ping: bool = False):
    seq, step = parse_cursor(cursor)
    conn = await psycopg.AsyncConnection.connect(pool.conninfo, autocommit=True)
    try:
        await conn.execute("LISTEN case_events")
        while True:
            for item in await asyncio.to_thread(backlog, pool, case_id, seq, step):
                seq, step = item.get("seq", seq), item.get("step_io_id", step)
                yield f"id: {seq}.{step}\ndata: {json.dumps(item)}\n\n"
            if once:
                return
            woke = False
            async for _ in conn.notifies(timeout=poll, stop_after=1):
                woke = True
            if ping and not woke:
                yield ": ping\n\n"  # lets the server notice a browser that went away
    finally:
        await conn.close()
