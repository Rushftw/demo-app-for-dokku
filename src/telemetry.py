"""OpenTelemetry setup: this file makes the app send metrics, logs and traces.

Everything goes to ONE place, the OpenTelemetry Collector. The Collector then
passes metrics to Prometheus, logs to Loki and traces to Jaeger.
"""

import logging
import os

from opentelemetry import metrics, trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Our own metric: +1 on every visit, with the endpoint name attached.
visits_counter = metrics.get_meter("demo-app").create_counter(
    "app.visits", unit="{visit}", description="Visits registered in Redis"
)


def setup_telemetry(app):
    # Show INFO messages in the console too (visible in `docker compose logs app`).
    logging.basicConfig(level=logging.INFO)

    # docker-compose.yml sets this address. On Dokku it is not set, so the app
    # from the CI/CD homework keeps running there without any monitoring.
    if not os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        return

    # The name this app has in Jaeger, Prometheus and Loki.
    resource = Resource.create({"service.name": "demo-app"})

    # 1) TRACES: the path of one request and how long each step took.
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)

    # 2) METRICS: numbers over time, sent every 5 seconds.
    reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(), export_interval_millis=5000
    )
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))

    # 3) LOGS: every logger.info(...) / logger.exception(...) message.
    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logger_provider)

    # Ready-made plugins: they measure FastAPI requests and Redis commands and
    # forward Python logs, so we don't have to do it by hand in every function.
    LoggingInstrumentor().instrument()
    RedisInstrumentor().instrument()
    FastAPIInstrumentor.instrument_app(app, exclude_spans=["send", "receive"])
