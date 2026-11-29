"""The live stream: one server-sent event per event-log entry and step record, in order, resumable, IDs only."""
import asyncio
import json

from reqagent.api import sse
from reqagent.stores import records as rec
from tests.api import fixture_case as fx


def _collect(pool, cursor="", n=100, wait=0.3):
    async def run():
        out = []
        gen = sse.stream(pool, fx.CASE, cursor, poll=0.1)
        try:
            while len(out) < n:
                out.append(await asyncio.wait_for(anext(gen), wait))
        except TimeoutError:
            pass
        finally:
            await gen.aclose()
        return out
    return asyncio.run(run())


def _parse(chunk):
    fields = dict(line.split(": ", 1) for line in chunk.strip().splitlines())
    return fields["id"], json.loads(fields["data"])


def test_stream_sends_events_in_order(system):
    items = [_parse(c)[1] for c in _collect(system.pool)]
    events = [i for i in items if "seq" in i]
    assert [e["seq"] for e in events] == sorted(e["seq"] for e in events)
    assert [e["type"] for e in events][:3] == ["package.ingested", "context.run", "context.completed"]
    assert events[-1] == {**events[-1], "type": "review.request", "component": "review.human", "status": "sent"}
    assert any(i.get("component") == "ingestion.adapter.text" and i.get("step_io_id") for i in items)
    agent_done = [e for e in events if e["type"] == "agent.completed"]
    assert {e["component"] for e in agent_done} == {"agent.precedent", "agent.live_system_verifier", "agent.external_research"}


def test_resume_from_last_event_id(system):
    first = _collect(system.pool)
    last_id, _ = _parse(first[-1])
    assert _collect(system.pool, last_id) == []
    middle_id, middle = _parse(first[5])
    rest = _collect(system.pool, middle_id)
    assert [_parse(c)[0] for c in rest] == [_parse(c)[0] for c in first[6:]]


def test_wakes_on_new_event(system):
    last_id, _ = _parse(_collect(system.pool)[-1])

    async def run():
        gen = sse.stream(system.pool, fx.CASE, last_id, poll=5)  # a long poll: only the notification can wake it in time
        task = asyncio.ensure_future(anext(gen))
        await asyncio.sleep(0.3)
        fx._event(system.pool, "review.decided", {"event": "review.decided", "case_id": fx.CASE, "decision": "approved"})
        chunk = await asyncio.wait_for(task, 2)
        await gen.aclose()
        return chunk
    assert _parse(asyncio.run(run()))[1]["status"] == "approved"


def test_no_content_in_stream(system):
    rec.record_step(system.pool, fx.CASE, fx.RUN, 1, "context.prepare", input_={"q": fx.SECRET_TEXT}, output={}, status="ok")
    chunks = _collect(system.pool)
    assert fx.SECRET_TEXT not in "".join(chunks)
    for c in chunks:
        assert set(_parse(c)[1]) <= {"seq", "step_io_id", "type", "component", "status", "at"}


def test_route_streams_with_headers(as_):
    with as_("u-sub-1").stream("GET", f"/api/cases/{fx.CASE}/events", params={"once": 1}) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        body = "".join(r.iter_text())
    assert "package.ingested" in body
