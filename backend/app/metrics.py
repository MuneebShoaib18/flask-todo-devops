"""Prometheus metrics: request count and response time, served on /metrics."""
import time

from flask import Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter(
    "todo_http_requests_total",
    "HTTP requests handled by the backend",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "todo_http_request_duration_seconds",
    "Time taken to answer a request",
    ["method", "endpoint"],
)
# Probes and scrapes would drown out real user traffic on the dashboard.
IGNORED_PREFIXES = ("/health/", "/metrics")


def register_metrics(app):
    @app.before_request
    def start_timer():
        g.start_time = time.perf_counter()

    @app.after_request
    def record(response):
        if request.path.startswith(IGNORED_PREFIXES):
            return response
        # Use the route pattern (/api/tasks/<int:task_id>), not the real URL.
        # One label value per task ID would flood Prometheus with time series.
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        elapsed = time.perf_counter() - g.get("start_time", time.perf_counter())
        REQUESTS.labels(request.method, endpoint, response.status_code).inc()
        LATENCY.labels(request.method, endpoint).observe(elapsed)
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)
