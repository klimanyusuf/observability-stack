"""A small instrumented HTTP service. It exports RED metrics that the SLO rules consume."""
from __future__ import annotations

import random
import time

from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest

BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.5)


class InstrumentedService:
    def __init__(self, registry: CollectorRegistry | None = None, seed: int = 7) -> None:
        self.registry = registry or CollectorRegistry()
        self.requests = Counter("http_requests_total", "HTTP requests", ["method", "route", "code"],
                                registry=self.registry)
        self.latency = Histogram("http_request_duration_seconds", "Request latency", ["route"],
                                 buckets=BUCKETS, registry=self.registry)
        self.failure_rate = 0.0
        self._rng = random.Random(seed)

    def handle(self, route: str) -> int:
        start = time.perf_counter()
        code = 500 if self._rng.random() < self.failure_rate else 200
        self.latency.labels(route=route).observe(time.perf_counter() - start)
        self.requests.labels(method="GET", route=route, code=str(code)).inc()
        return code

    def metrics(self) -> bytes:
        return generate_latest(self.registry)
