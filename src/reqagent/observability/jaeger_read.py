"""Reading traces back from Jaeger's query API (api/v3), for the API's trace routes and for run metrics (plan Task 4.1)."""
import json
from datetime import UTC, datetime, timedelta

import httpx

from reqagent.core import ids


def _value(v: dict):
    """An OTLP JSON attribute value: int64 comes as a string."""
    kind, x = next(iter(v.items()))
    return int(x) if kind == "intValue" else x


class JaegerRead:
    def __init__(self, url: str, timeout: float = 10):
        self.url, self.timeout = url.rstrip("/"), timeout

    def _spans(self, path: str, params=None) -> list[dict]:
        r = httpx.get(f"{self.url}/api/v3/{path}", params=params, timeout=self.timeout)
        if r.status_code == 404:
            return []
        r.raise_for_status()
        return [s for rs in r.json()["result"]["resourceSpans"] for ss in rs["scopeSpans"] for s in ss["spans"]]

    def trace(self, trace_id: str) -> list[dict]:
        """A case's spans as {span_id, parent_id, trace_id, name, attributes, start_ns, end_ns}. Empty if not there yet."""
        return [{"span_id": s["spanId"], "parent_id": s.get("parentSpanId") or None, "trace_id": s["traceId"],
                 "name": s["name"], "attributes": {a["key"]: _value(a["value"]) for a in s.get("attributes", [])},
                 "start_ns": int(s["startTimeUnixNano"]), "end_ns": int(s["endTimeUnixNano"])}
                for s in self._spans(f"traces/{ids.otel_trace_id(trace_id):032x}")]

    def search(self, case_id: str, *, days: int = 30) -> list[str]:
        """The trace IDs (hex) with a span for this case in the last `days` (Jaeger keeps traces 30 days)."""
        now = datetime.now(UTC)
        spans = self._spans("traces", {"query.service_name": "reqagent", "query.attributes": json.dumps({"case_id": case_id}),
                                       "query.num_traces": 20,
                                       "query.start_time_min": (now - timedelta(days=days)).isoformat(),
                                       "query.start_time_max": (now + timedelta(minutes=5)).isoformat()})
        return sorted({s["traceId"] for s in spans})
