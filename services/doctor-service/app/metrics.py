"""Метрики сервиса в формате Prometheus."""
import time

from fastapi import FastAPI, Request, Response
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Gauge,
                               Histogram, generate_latest)
from starlette.middleware.base import BaseHTTPMiddleware

REQUEST_TOTAL = Counter(
    "http_requests_total", "Количество HTTP-запросов",
    ["service", "method", "path", "status"])
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds", "Длительность обработки запроса",
    ["service", "method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0))
IN_PROGRESS = Gauge(
    "http_requests_in_progress", "Запросы в обработке", ["service"])
EVENTS_PUBLISHED = Counter(
    "events_published_total", "Опубликованные события",
    ["service", "routing_key"])
EVENTS_CONSUMED = Counter(
    "events_consumed_total", "Обработанные события",
    ["service", "routing_key"])

SKIP = ("/metrics", "/docs", "/redoc", "/openapi.json")


class MetricsMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, service_name: str) -> None:
        super().__init__(app)
        self.service = service_name

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith(SKIP):
            return await call_next(request)
        IN_PROGRESS.labels(self.service).inc()
        started = time.perf_counter()
        status = "500"
        try:
            response = await call_next(request)
            status = str(response.status_code)
            return response
        finally:
            route = request.scope.get("route")
            # шаблон маршрута, а не конкретный UUID: иначе растёт кардинальность
            path = getattr(route, "path", request.url.path)
            REQUEST_TOTAL.labels(
                self.service, request.method, path, status).inc()
            REQUEST_DURATION.labels(
                self.service, request.method, path
            ).observe(time.perf_counter() - started)
            IN_PROGRESS.labels(self.service).dec()


def metrics_endpoint(request: Request) -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def instrument(app: FastAPI, service_name: str) -> None:
    app.add_middleware(MetricsMiddleware, service_name=service_name)
    app.add_route("/metrics", metrics_endpoint)
