"""OpenTelemetry tracing. One trace per case; spans carry IDs, counts, statuses and reason codes, never content.
Spans go over OTLP to the local OpenTelemetry Collector, which strips any other attribute again and sends them to Jaeger."""
import random
import time
from contextlib import contextmanager

import httpx
from opentelemetry import context as otel_context
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import NonRecordingSpan, SpanContext, Status, StatusCode, TraceFlags

from reqagent.core import ids
from reqagent.core.enums import ReasonCode, SpanStatus

# Keep in step with otel/collector.yaml (a test checks it).
ALLOWED_ATTRIBUTES = ("case_id", "run_id", "task_id", "round", "component", "status", "reason_code", "attempt",
                      "duration_ms", "count", "agent_id", "model", "provider", "template_id", "template_version",
                      "tokens_in", "tokens_out", "repairs",
                      "cost_usd", "list_cost_usd")  # cost: a plan addition, set by the masking processor
# OpenInference's own keys on LangGraph and DSPy spans: kinds, model names and token counts, never inputs or outputs.
OPENINFERENCE_ATTRIBUTES = ("openinference.span.kind", "llm.model_name", "llm.provider", "llm.token_count.prompt",
                            "llm.token_count.completion", "llm.token_count.total")

_provider: TracerProvider | None = None
_exporting: set[str] = set()
_instrumented = False


def provider() -> TracerProvider:
    global _provider
    if _provider is None:
        _provider = TracerProvider(resource=Resource.create({"service.name": "reqagent"}))
        trace.set_tracer_provider(_provider)
    return _provider


def setup(otlp_endpoint: str) -> None:
    """Send spans to the OpenTelemetry Collector, masked first, and trace LangGraph and DSPy. Once per endpoint."""
    from reqagent.observability.masking import MaskingProcessor
    from reqagent.observability.prices import load_prices

    if otlp_endpoint not in _exporting:
        _exporting.add(otlp_endpoint)
        exporter = OTLPSpanExporter(endpoint=f"{otlp_endpoint}/v1/traces")
        provider().add_span_processor(MaskingProcessor(BatchSpanProcessor(exporter), prices=load_prices()))
    instrument()


def instrument() -> None:
    """OpenInference spans for LangGraph (through LangChain) and DSPy, with inputs and outputs hidden at source
    (OPENINFERENCE_HIDE_INPUTS / _OUTPUTS). LangChain's node spans do not become the current context, so DSPy spans
    nest under the span each node opens itself."""
    global _instrumented
    if _instrumented:
        return
    from openinference.instrumentation import TraceConfig
    from openinference.instrumentation.dspy import DSPyInstrumentor
    from openinference.instrumentation.langchain import LangChainInstrumentor

    config = TraceConfig(hide_inputs=True, hide_outputs=True)
    DSPyInstrumentor().instrument(tracer_provider=provider(), config=config)
    LangChainInstrumentor().instrument(tracer_provider=provider(), config=config)
    _instrumented = True


class Span:
    def __init__(self, otel_span):
        self._span = otel_span
        self._status = SpanStatus.ok

    def set(self, **attrs) -> None:
        for k, v in attrs.items():
            if k in ALLOWED_ATTRIBUTES and v is not None:
                self._span.set_attribute(k, v)

    def status(self, status: SpanStatus) -> None:
        self._status = status

    def fail(self, reason: ReasonCode) -> None:
        self._status = SpanStatus.failed
        self._span.set_attribute("reason_code", reason)


@contextmanager
def span(component: str, *, trace_id: str | None = None, not_failures: tuple = (), **attrs):
    """A span named after the component. With trace_id, it joins that case's trace even with no parent span.
    Exceptions in `not_failures` pass through without marking the span failed (e.g. a graph pausing for a person)."""
    token = None
    if trace_id and not trace.get_current_span().get_span_context().is_valid:
        parent = SpanContext(ids.otel_trace_id(trace_id), random.getrandbits(64), is_remote=True, trace_flags=TraceFlags(1))
        token = otel_context.attach(trace.set_span_in_context(NonRecordingSpan(parent)))
    start = time.perf_counter()
    try:
        with provider().get_tracer("reqagent").start_as_current_span(component, record_exception=False,
                                                                       set_status_on_exception=False) as otel_span:
            s = Span(otel_span)
            s.set(component=component, **attrs)
            try:
                yield s
            except not_failures:
                raise
            except Exception:
                s.fail(ReasonCode.internal_error)
                raise
            finally:
                otel_span.set_attribute("status", s._status)
                otel_span.set_attribute("duration_ms", round((time.perf_counter() - start) * 1000, 3))
                if s._status is SpanStatus.failed:
                    otel_span.set_status(Status(StatusCode.ERROR))
    finally:
        if token is not None:
            otel_context.detach(token)


def read_trace(jaeger_url: str, trace_id: str) -> list[dict]:
    """A case's spans from Jaeger's query API, as {name, attributes, start_ns, end_ns}. Empty if not there yet."""
    r = httpx.get(f"{jaeger_url}/api/v3/traces/{ids.otel_trace_id(trace_id):032x}", timeout=10)
    if r.status_code == 404:
        return []
    r.raise_for_status()
    out = []
    for rs in r.json()["result"]["resourceSpans"]:
        for ss in rs["scopeSpans"]:
            for s in ss["spans"]:
                attrs = {a["key"]: next(iter(a["value"].values())) for a in s.get("attributes", [])}
                out.append({"name": s["name"], "attributes": attrs,
                            "start_ns": int(s["startTimeUnixNano"]), "end_ns": int(s["endTimeUnixNano"])})
    return out
