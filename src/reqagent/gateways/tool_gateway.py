"""Tool gateway: the only way to a live system or the public web (multi-agent-layer-spec.md §4.5 T3, §4.6 W2/W4;
architecture-overview.md §4.7; plan Task 4.5, decision B2, GAP-014).

Every call is checked, in this order: the grant gives the calling component the call permission on the system (Cedar),
and the grant names that system; the tool is on the system's allow-list in config/connectors.yaml; the system and the
tool are read-only; the tool's definition matches the pinned hash; for the ticket system, the project is allowed for
the case's account (B2); for the web, the host is allow-listed. Then the call runs under the system's own service
identity (never the agent's), at most N calls a second per system, with a timeout per call and retries with backoff,
after which it fails with tool_unavailable. An error the system reports is tool_error."""
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path
from urllib.parse import urlparse

from reqagent.core.enums import ReasonCode
from reqagent.gateways.mcp_client import McpClient, McpError
from reqagent.identity.permissions import PermissionRefused

ROOT = Path(__file__).resolve().parents[3]
WEB = "public_sources"


class GatewayError(Exception):
    def __init__(self, reason: ReasonCode | str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = ReasonCode(reason), detail


class NotPermitted(GatewayError):
    """The record is in a project this customer account may not see: an answer for the reviewer, not a failure."""


def tool_hash(tool: dict) -> str:
    """The pin of a tool's definition: its name, description, input schema and annotations."""
    keep = {k: tool.get(k) for k in ("name", "description", "inputSchema", "annotations")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()


class ToolGateway:
    def __init__(self, *, permissions, connectors: dict, pins: dict[str, str], timeout_s: float = 20, retries: int = 2,
                 backoff: list[float] = (1, 2, 4), calls_per_second: float = 5, allowed_domains=(), web: dict | None = None,
                 clients: dict | None = None, sleep=time.sleep):
        self.permissions, self.connectors, self.pins = permissions, connectors, pins
        self.timeout_s, self.retries, self.backoff = timeout_s, retries, list(backoff)
        self.interval = 1 / calls_per_second if calls_per_second else 0
        self.allowed_domains = set(allowed_domains)
        self.web = web or {}  # "search": (query, max_results) -> results, "fetch": (url, timeout) -> (status, type, bytes)
        self.sleep = sleep
        self._clients = dict(clients or {})
        self._tools: dict[str, dict[str, dict]] = {}  # system -> tool name -> definition, checked against the pins
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=8)

    # --- checks ----------------------------------------------------------------------------------------------------------
    def _allowed(self, system: str, grant_id, component: str, case_id: str, target: str):
        resource = WEB if system == WEB else f"live_system:{system}"
        try:
            self.permissions.require(grant_id, action="call", resource=resource, component=component, case_id=case_id,
                                     target=target, checked_by="tool_gateway")
        except PermissionRefused as e:
            raise GatewayError(ReasonCode.internal_error, f"refused: {e.reason}") from None
        grant = self.permissions.identity.verify(grant_id)
        if not any(p.action == "call" and p.resource == resource for p in grant.permissions):
            raise GatewayError(ReasonCode.internal_error, f"refused: the grant does not name {resource}")

    def _client(self, system: str):
        client = self._clients.get(system)
        if client is not None and getattr(client, "running", True):
            return client
        conn = self.connectors[system]
        command = [sys.executable if c == "python" else c for c in conn["command"]]
        try:
            client = McpClient(command, cwd=str(ROOT), env=conn.get("env"))
        except Exception as e:  # noqa: BLE001 - the server would not start
            raise ConnectionError(f"{system} did not start: {type(e).__name__}") from None
        self._clients[system] = client
        self._tools.pop(system, None)
        return client

    def _definitions(self, system: str, client) -> dict[str, dict]:
        if system not in self._tools:
            listed = {t["name"]: t for t in client.list_tools(timeout=self.timeout_s)}
            self._tools[system] = listed
        return self._tools[system]

    def _check_tool(self, system: str, name: str, definitions: dict[str, dict]) -> None:
        conn = self.connectors[system]
        if not conn.get("read_only"):
            raise GatewayError(ReasonCode.internal_error, f"refused: {system} is not registered read-only")
        if name not in conn.get("tools", []):
            raise GatewayError(ReasonCode.internal_error, f"refused: {system}.{name} is not on the allow-list")
        tool = definitions.get(name)
        if tool is None:
            raise GatewayError(ReasonCode.tool_error, f"{system} has no tool {name}")
        if not (tool.get("annotations") or {}).get("readOnlyHint"):
            raise GatewayError(ReasonCode.internal_error, f"refused: {system}.{name} is not a read-only tool")
        pin = self.pins.get(f"{system}.{name}")
        if pin is None or tool_hash(tool) != pin:
            raise GatewayError(ReasonCode.tool_error, f"refused: the definition of {system}.{name} is not the pinned one")

    def _project(self, system: str, args: dict, account_id: str | None) -> None:
        by_account = self.connectors[system].get("projects_by_account")
        key = args.get("key") or (f"{args['project']}-" if "project" in args else None)
        if by_account is None or key is None:
            return
        if key.split("-")[0] not in by_account.get(account_id, []):
            raise NotPermitted(ReasonCode.internal_error, f"refused: project {key.split('-')[0]} is not allowed for this account")

    def _wait_rate(self, system: str) -> None:
        with self._lock:
            now = time.monotonic()
            wait = self._last.get(system, 0) + self.interval - now
            self._last[system] = max(now, self._last.get(system, 0) + self.interval)
        if wait > 0:
            self.sleep(wait)

    # --- the call --------------------------------------------------------------------------------------------------------
    def call(self, tool: str, args: dict, *, grant_id, component: str, case_id: str, account_id: str | None = None):
        """One tool call, e.g. "ticket_system.get_issue" or "public_sources.fetch". Returns the system's raw response."""
        system, _, name = tool.partition(".")
        target = args.get("key") or args.get("url") or args.get("query")
        self._allowed(system, grant_id, component, case_id, target)
        if system == WEB:
            if name == "fetch":
                host = urlparse(args["url"]).hostname or ""
                if host not in self.allowed_domains:
                    raise GatewayError(ReasonCode.internal_error, f"refused: {host} is not an allow-listed domain")
            handler = self.web.get(name)
            if handler is None:
                raise GatewayError(ReasonCode.tool_unavailable, f"no web {name}")
            return self._retry(system, lambda: self._timed(lambda: handler(**args, timeout=self.timeout_s)))
        if system not in self.connectors:
            raise GatewayError(ReasonCode.internal_error, f"refused: {system} is not a registered system")
        self._project(system, args, account_id)

        def attempt():
            client = self._client(system)
            self._check_tool(system, name, self._definitions(system, client))
            return client.call(name, args, timeout=self.timeout_s)

        return self._retry(system, attempt)

    def _timed(self, fn):
        try:
            return self._pool.submit(fn).result(self.timeout_s)
        except FutureTimeout:
            raise TimeoutError("the call took longer than its timeout") from None

    def _retry(self, system: str, fn):
        last = None
        for n in range(1 + self.retries):
            if n:
                self.sleep(self.backoff[min(n - 1, len(self.backoff) - 1)])
            self._wait_rate(system)
            try:
                return fn()
            except GatewayError:
                raise
            except McpError as e:
                raise GatewayError(ReasonCode.tool_error, f"{system}: {e}") from None
            except (TimeoutError, ConnectionError, OSError) as e:
                last = e
        raise GatewayError(ReasonCode.tool_unavailable, f"{system} did not answer after {1 + self.retries} tries: "
                                                       f"{type(last).__name__}")

    def close(self) -> None:
        for client in self._clients.values():
            client.close()
        self._clients.clear()
        self._pool.shutdown(wait=False, cancel_futures=True)
