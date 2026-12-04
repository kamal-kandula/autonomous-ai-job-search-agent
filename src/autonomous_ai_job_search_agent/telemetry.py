"""Optional OpenTelemetry and Langfuse instrumentation."""
from __future__ import annotations

import os


def instrument_fastapi(app) -> bool:
    if not os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT") and not os.environ.get("LANGFUSE_PUBLIC_KEY"):
        return False
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except ImportError as exc:
        raise RuntimeError("Tracing requires pip install -e '.[observability]'") from exc
    provider = TracerProvider(resource=Resource.create({"service.name": "autonomous-ai-job-search-agent"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    return True


def get_langfuse_client():
    if not os.environ.get("LANGFUSE_PUBLIC_KEY"):
        return None
    try:
        from langfuse import get_client
    except ImportError as exc:
        raise RuntimeError("Langfuse requires pip install -e '.[observability]'") from exc
    return get_client()
