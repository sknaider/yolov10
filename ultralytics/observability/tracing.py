# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
OpenTelemetry distributed tracing for YOLOv10.
"""

from typing import Optional
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource


def setup_tracing(
    service_name: str = "yolov10",
    otlp_endpoint: Optional[str] = None
) -> trace.Tracer:
    """
    Setup OpenTelemetry tracing.

    Args:
        service_name: Name of the service
        otlp_endpoint: OTLP collector endpoint (e.g., 'localhost:4317')

    Returns:
        Tracer instance

    Example:
        >>> tracer = setup_tracing("yolov10", "localhost:4317")
        >>> with tracer.start_as_current_span("inference"):
        ...     model.predict(image)
    """
    resource = Resource(attributes={
        "service.name": service_name
    })

    provider = TracerProvider(resource=resource)

    if otlp_endpoint:
        otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
        span_processor = BatchSpanProcessor(otlp_exporter)
        provider.add_span_processor(span_processor)

    trace.set_tracer_provider(provider)
    tracer = trace.get_tracer(__name__)

    print(f"✓ OpenTelemetry tracing configured for {service_name}")
    if otlp_endpoint:
        print(f"  → Exporting to {otlp_endpoint}")

    return tracer


# Default tracer
tracer = trace.get_tracer(__name__)
