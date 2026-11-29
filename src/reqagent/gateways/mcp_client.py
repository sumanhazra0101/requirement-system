"""MCP client over stdio, for the connectors behind the tool gateway (multi-agent-layer-spec.md §4.5 T4; plan Task 4.5).

One server process per client, kept open on a background event loop, so each call is one MCP request and a slow call
doesn't hold up the next one. Calls are synchronous with a timeout."""
import asyncio
import json
import os
import threading

from mcp.client import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


class McpError(RuntimeError):
    """The server answered with an error."""


class McpClient:
    def __init__(self, command: list[str], *, env: dict | None = None, cwd: str | None = None, start_timeout: float = 30):
        self._params = StdioServerParameters(command=command[0], args=command[1:], env={**os.environ, **(env or {})}, cwd=cwd)
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        self._session: ClientSession | None = None
        self._stop: asyncio.Event | None = None
        ready = asyncio.run_coroutine_threadsafe(self._open(), self._loop)
        self._serving = None
        ready.result(start_timeout)

    async def _open(self):
        started = self._loop.create_future()
        self._stop = asyncio.Event()

        async def serve():
            try:
                async with stdio_client(self._params) as (read, write), ClientSession(read, write) as session:
                    await session.initialize()
                    self._session = session
                    started.set_result(None)
                    await self._stop.wait()
            except BaseException as e:  # noqa: BLE001 - reported to whoever waits on the start
                if not started.done():
                    started.set_exception(e)
            finally:
                self._session = None

        self._serving = self._loop.create_task(serve())
        await started

    def _run(self, coro, timeout: float):
        if self._session is None:
            raise ConnectionError("the MCP server is not running")
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        try:
            return future.result(timeout)
        except TimeoutError:
            future.cancel()
            raise

    def list_tools(self, timeout: float = 20) -> list[dict]:
        result = self._run(self._session.list_tools(), timeout)
        return [t.model_dump(mode="json", by_alias=True, exclude_none=True) for t in result.tools]

    def call(self, name: str, arguments: dict, timeout: float = 20):
        result = self._run(self._session.call_tool(name, arguments), timeout)
        text = "".join(getattr(c, "text", "") for c in result.content)
        if result.is_error:
            raise McpError(text[:300])
        if result.structured_content is not None:
            content = result.structured_content
            return content.get("result", content) if set(content) == {"result"} else content
        return json.loads(text) if text else None

    @property
    def running(self) -> bool:
        return self._session is not None

    def close(self) -> None:
        if self._stop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._stop.set)
            if self._serving is not None:
                try:
                    asyncio.run_coroutine_threadsafe(asyncio.wait_for(asyncio.shield(self._serving), 10), self._loop).result(12)
                except Exception:  # noqa: BLE001 - closing: the process is gone either way
                    pass
            self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=5)
