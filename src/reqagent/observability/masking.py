"""The masking span processor (plan Task 4.1; architecture-overview.md §6.1 "IDs, not content"). It sits in front of
the exporter and passes on a copy of each span with only the allow-listed attributes, no events and no status text,
so nothing a library or a slip writes to a span leaves the process. The Collector applies the same list again.
It also adds the cost of a priced model call (cost_usd, list_cost_usd) from the span's model and token counts."""
from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor
from opentelemetry.trace import Link, Status

from reqagent.observability.prices import cost


class MaskingProcessor(SpanProcessor):
    def __init__(self, inner: SpanProcessor, allowed=None, prices: dict | None = None):
        from reqagent.observability.tracing import ALLOWED_ATTRIBUTES, OPENINFERENCE_ATTRIBUTES

        self.inner = inner
        self.allowed = frozenset(allowed or ALLOWED_ATTRIBUTES + OPENINFERENCE_ATTRIBUTES)
        self.prices = prices or {}

    def on_start(self, span, parent_context=None) -> None:
        self.inner.on_start(span, parent_context)

    def on_end(self, span: ReadableSpan) -> None:
        attrs = {k: v for k, v in (span.attributes or {}).items() if k in self.allowed}
        if "tokens_in" in attrs or "tokens_out" in attrs:
            actual, listed = cost(self.prices, attrs.get("model"), attrs.get("tokens_in") or 0, attrs.get("tokens_out") or 0)
            if listed is not None:
                attrs.update(cost_usd=actual, list_cost_usd=listed)
        self.inner.on_end(ReadableSpan(
            name=span.name, context=span.context, parent=span.parent, resource=span.resource, attributes=attrs,
            links=[Link(link.context) for link in span.links], kind=span.kind, status=Status(span.status.status_code),
            start_time=span.start_time, end_time=span.end_time, instrumentation_scope=span.instrumentation_scope))

    def shutdown(self) -> None:
        self.inner.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return self.inner.force_flush(timeout_millis)
