"""OpenTelemetry tracing: one trace per case, allow-listed attributes only (plan Task 4.1)."""
import time
from pathlib import Path

import pytest
import yaml
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from reqagent.core import ids
from reqagent.core.enums import ReasonCode, SpanStatus
from reqagent.observability import tracing

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def spans():
    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(SimpleSpanProcessor(exporter))
    yield exporter
    exporter.clear()


def _attrs(s):
    return dict(s.attributes)


def test_one_trace_per_case(spans):
    with tracing.span("orchestrator.context_run", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142"):
        pass
    with tracing.span("orchestrator.agent_run", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142"):
        with tracing.span("agent.precedent.task_intake", case_id="RC-2026-0142"):
            pass
    got = spans.get_finished_spans()
    assert {s.context.trace_id for s in got} == {ids.otel_trace_id("tr-4f1c2a9e")}
    child = next(s for s in got if s.name == "agent.precedent.task_intake")
    parent = next(s for s in got if s.name == "orchestrator.agent_run")
    assert child.parent.span_id == parent.context.span_id


def test_span_attributes_allow_list(spans):
    with tracing.span("context.case_loader", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142",
                      text="We need blocking", quote="secret words", count=4):
        pass
    a = _attrs(spans.get_finished_spans()[0])
    assert "text" not in a and "quote" not in a and a["count"] == 4


def test_every_span_has_required_attributes(spans):
    with tracing.span("context.prepare", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142"):
        pass
    a = _attrs(spans.get_finished_spans()[0])
    assert a["case_id"] == "RC-2026-0142" and a["component"] == "context.prepare" and a["status"] == "ok"
    assert a["duration_ms"] >= 0


def test_failed_span_records_reason_code_and_error_status(spans):
    with tracing.span("agent.live_system_verifier.step.S1", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142") as s:
        s.fail(ReasonCode.tool_unavailable)
    got = spans.get_finished_spans()[0]
    assert _attrs(got)["status"] == SpanStatus.failed and _attrs(got)["reason_code"] == "tool_unavailable"
    assert got.status.status_code is StatusCode.ERROR


def test_span_status_can_be_set(spans):
    with tracing.span("retrieval.rerank", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142") as s:
        s.status(SpanStatus.skipped)
    assert _attrs(spans.get_finished_spans()[0])["status"] == "skipped"


def test_exception_marks_span_failed_internal_error(spans):
    with pytest.raises(ValueError):
        with tracing.span("context.prepare", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142"):
            raise ValueError("boom")
    a = _attrs(spans.get_finished_spans()[0])
    assert a["status"] == "failed" and a["reason_code"] == "internal_error"


def test_allow_list_matches_collector():
    collector = yaml.safe_load((ROOT / "otel" / "collector.yaml").read_text())
    allowed = {"service.name", *tracing.ALLOWED_ATTRIBUTES, *tracing.OPENINFERENCE_ATTRIBUTES}
    assert allowed == set(collector["processors"]["redaction"]["allowed_keys"])


@pytest.mark.docker
def test_trace_reaches_jaeger():
    trace = ids.trace_id()
    tracing.setup("http://localhost:4318")
    with tracing.span("orchestrator.smoke", trace_id=trace, case_id="RC-TEST-0001"):
        pass
    tracing.provider().force_flush()
    for _ in range(20):
        got = tracing.read_trace("http://localhost:16686", trace)
        if got:
            break
        time.sleep(0.5)
    assert [s["name"] for s in got] == ["orchestrator.smoke"]
    assert got[0]["attributes"]["case_id"] == "RC-TEST-0001"


# --- masking, cost on model spans, OpenInference, Jaeger reads ------------------------------------------------
@pytest.fixture
def masked():
    """Spans as they leave the process: through the masking processor."""
    from reqagent.observability.masking import MaskingProcessor

    exporter = InMemorySpanExporter()
    tracing.provider().add_span_processor(MaskingProcessor(SimpleSpanProcessor(exporter), prices=PRICES))
    yield exporter
    exporter.clear()


PRICES = {"m-paid": {"input": 1.0, "output": 2.0, "tier": "paid"}, "m-free": {"input": 0.3, "output": 2.5, "tier": "free"}}


def test_masking_drops_content_attributes(masked):
    """Code that writes to the OpenTelemetry span directly (a library, or a slip) still cannot export content."""
    from opentelemetry import trace

    with pytest.raises(ValueError):
        with tracing.span("context.extract_items", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142", count=3):
            raw = trace.get_current_span()
            raw.set_attribute("text", "We need blocking")
            raw.set_attribute("evidence", "quote from the call")
            raw.set_attribute("comment", "reviewer comment")
            raw.add_event("note", {"text": "more words"})
            raw.set_status(StatusCode.ERROR, "the customer said X")
            raise ValueError("the customer said X")
    got = masked.get_finished_spans()[0]
    a = _attrs(got)
    assert not {"text", "evidence", "comment"} & set(a)
    assert a["case_id"] == "RC-2026-0142" and a["count"] == 3 and a["status"] == "failed"
    assert set(a) <= set(tracing.ALLOWED_ATTRIBUTES + tracing.OPENINFERENCE_ATTRIBUTES)
    assert got.events == () and not got.status.description and got.status.status_code is StatusCode.ERROR


def test_masking_adds_cost_to_model_spans(masked):
    with tracing.span("service.model_gateway", case_id="RC-2026-0142", model="m-paid", tokens_in=1000, tokens_out=500):
        pass
    with tracing.span("service.model_gateway", case_id="RC-2026-0142", model="m-free", tokens_in=1000, tokens_out=500):
        pass
    with tracing.span("model_step.model_call", case_id="RC-2026-0142", model="model_gateway", tokens_in=0, tokens_out=0):
        pass
    paid, free, step = (_attrs(s) for s in masked.get_finished_spans())
    assert paid["cost_usd"] == pytest.approx(0.002) and paid["list_cost_usd"] == pytest.approx(0.002)
    assert free["cost_usd"] == 0 and free["list_cost_usd"] == pytest.approx(0.00155)
    assert "cost_usd" not in step  # not a priced model


@pytest.fixture
def openinference():
    from openinference.instrumentation.dspy import DSPyInstrumentor
    from openinference.instrumentation.langchain import LangChainInstrumentor

    tracing.instrument()
    yield
    DSPyInstrumentor().uninstrument()
    LangChainInstrumentor().uninstrument()
    tracing._instrumented = False


def _dspy_call(question):
    import dspy
    from dspy.utils import DummyLM

    with dspy.context(lm=DummyLM([{"answer": "SECRET-ANSWER"}]), adapter=dspy.JSONAdapter()):
        return dspy.Predict("question -> answer")(question=question).answer


def test_openinference_hides_inputs_outputs(spans, masked, openinference):
    assert _dspy_call("SECRET-QUESTION") == "SECRET-ANSWER"
    raw = [s for s in spans.get_finished_spans() if "openinference.span.kind" in s.attributes]
    assert raw, "DSPy made no spans"
    for s in raw:  # hidden at source ...
        assert not any("SECRET" in str(v) for v in s.attributes.values()), s.name
    for s in masked.get_finished_spans():  # ... and only allow-listed keys leave the process
        assert set(s.attributes) <= set(tracing.ALLOWED_ATTRIBUTES + tracing.OPENINFERENCE_ATTRIBUTES)
        assert "input.value" not in s.attributes and "output.value" not in s.attributes


def test_dspy_span_nested_under_langgraph_node(spans, openinference):
    """LangChain's node spans are not made the current context, so a node opens its own span (as the orchestrator's
    and the layers' nodes do) and DSPy's spans nest under it, in the case's trace (plan risk table)."""
    from typing import TypedDict

    from langgraph.graph import END, START, StateGraph

    class State(TypedDict):
        q: str
        a: str

    def extract(s):
        with tracing.span("context.extract_items", trace_id="tr-4f1c2a9e", case_id="RC-2026-0142"):
            return {"a": _dspy_call(s["q"])}

    g = StateGraph(State)
    g.add_node("extract", extract)
    g.add_edge(START, "extract")
    g.add_edge("extract", END)
    g.compile().invoke({"q": "SECRET-QUESTION", "a": ""})
    got = spans.get_finished_spans()
    by_id = {s.context.span_id: s for s in got}
    node = next(s for s in got if s.name == "context.extract_items")
    lm = next(s for s in got if s.attributes.get("openinference.span.kind") == "LLM")
    chain, p = [], lm
    while p.parent is not None and p.parent.span_id in by_id:
        p = by_id[p.parent.span_id]
        chain.append(p.name)
    assert "context.extract_items" in chain
    assert lm.context.trace_id == node.context.trace_id == ids.otel_trace_id("tr-4f1c2a9e")
    assert any(s.name == "extract" for s in got)  # LangGraph's own node span is there too


@pytest.mark.docker
def test_span_through_collector_read_back_from_jaeger():
    """Through setup(): masked in-process, redacted again by the Collector, then read and searched in Jaeger."""
    from opentelemetry import trace as otel_trace

    from reqagent.observability.jaeger_read import JaegerRead

    case = f"RC-TEST-{ids.trace_id()[3:]}"
    trace = ids.trace_id()
    tracing.setup("http://localhost:4318")
    with tracing.span("orchestrator.smoke", trace_id=trace, case_id=case, run_id="run-x"):
        with tracing.span("service.model_gateway", case_id=case, model="gemini/gemini-3.5-flash-lite",
                          tokens_in=1000, tokens_out=100):
            otel_trace.get_current_span().set_attribute("comment", "a reviewer's words")
    tracing.provider().force_flush()
    jaeger = JaegerRead("http://localhost:16686")
    for _ in range(30):
        got = jaeger.trace(trace)
        if len(got) == 2:
            break
        time.sleep(0.5)
    by_name = {s["name"]: s for s in got}
    gw = by_name["service.model_gateway"]
    assert gw["parent_id"] == by_name["orchestrator.smoke"]["span_id"]
    assert gw["attributes"]["tokens_in"] == 1000 and "comment" not in gw["attributes"]
    assert gw["attributes"]["cost_usd"] == 0 and gw["attributes"]["list_cost_usd"] > 0
    assert jaeger.search(case) == [trace_hex(trace)]


def trace_hex(trace):
    return f"{ids.otel_trace_id(trace):032x}"
