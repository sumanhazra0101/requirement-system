import pytest
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from reqagent.observability import tracing

_EXPORTER = InMemorySpanExporter()
tracing.provider().add_span_processor(SimpleSpanProcessor(_EXPORTER))


@pytest.fixture
def spans():
    _EXPORTER.clear()
    return _EXPORTER
