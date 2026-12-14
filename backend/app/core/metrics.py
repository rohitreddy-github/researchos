"""Prometheus metrics.

Request-side metrics are recorded in-process. Worker activity happens in other
processes, so queue depth, job results and AI usage are read from Redis and PostgreSQL
each time Prometheus scrapes ``/metrics``.
"""

from collections.abc import Iterator

from prometheus_client import REGISTRY, Counter, Histogram
from prometheus_client.core import GaugeMetricFamily
from prometheus_client.registry import Collector
from sqlalchemy import func, select

from app.core.logging import get_logger

logger = get_logger(__name__)

HTTP_REQUESTS = Counter(
    "http_requests_total", "HTTP requests", ["method", "route", "status"]
)
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60),
)
SEARCH_LATENCY = Histogram(
    "search_duration_seconds",
    "Hybrid search latency",
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5),
)
AI_LATENCY = Histogram(
    "ai_generation_duration_seconds",
    "LLM call latency in the API process",
    ["provider", "outcome"],
    buckets=(0.5, 1, 2, 5, 10, 20, 40, 80, 120),
)
UPLOADS = Counter("paper_uploads_total", "Accepted paper uploads")
UPLOAD_BYTES = Counter("paper_upload_bytes_total", "Bytes of accepted uploads")


class PlatformCollector(Collector):
    """Reads worker and usage state at scrape time."""

    def describe(self) -> list:
        return []  # avoids touching the database when the collector is registered

    def collect(self) -> Iterator[GaugeMetricFamily]:
        try:
            yield from self._queue()
        except Exception as exc:
            logger.warning("Queue metrics unavailable", extra={"error": str(exc)})
        try:
            yield from self._database()
        except Exception as exc:
            logger.warning("Database metrics unavailable", extra={"error": str(exc)})

    @staticmethod
    def _queue() -> Iterator[GaugeMetricFamily]:
        from app.core.cache import get_redis

        yield GaugeMetricFamily(
            "celery_queue_length",
            "Tasks waiting in the broker queue",
            value=get_redis().llen("celery"),
        )

    @staticmethod
    def _database() -> Iterator[GaugeMetricFamily]:
        from app.db.session import SessionLocal
        from app.models.paper import ProcessingJob
        from app.models.usage import AIUsage

        with SessionLocal() as db:
            jobs = GaugeMetricFamily(
                "processing_jobs", "Processing jobs by status", labels=["status"]
            )
            for status, count in db.execute(
                select(ProcessingJob.status, func.count()).group_by(ProcessingJob.status)
            ):
                jobs.add_metric([status], count)
            yield jobs

            seconds = func.extract(
                "epoch", ProcessingJob.finished_at - ProcessingJob.started_at
            )
            average = db.scalar(
                select(func.avg(seconds)).where(
                    ProcessingJob.status == "completed",
                    ProcessingJob.finished_at > func.now() - func.make_interval(0, 0, 0, 1),
                )
            )
            yield GaugeMetricFamily(
                "processing_job_duration_seconds_avg",
                "Average duration of jobs completed in the last 24 hours",
                value=float(average or 0),
            )

            calls = GaugeMetricFamily(
                "ai_requests", "AI requests", labels=["feature", "outcome"]
            )
            latency = GaugeMetricFamily(
                "ai_request_latency_ms_avg", "Average AI latency", labels=["feature"]
            )
            totals: dict[str, list[float]] = {}
            for feature, ok, count, avg_ms in db.execute(
                select(
                    AIUsage.feature,
                    AIUsage.success,
                    func.count(),
                    func.avg(AIUsage.latency_ms),
                ).group_by(AIUsage.feature, AIUsage.success)
            ):
                calls.add_metric([feature, "success" if ok else "failure"], count)
                weighted = totals.setdefault(feature, [0.0, 0.0])
                weighted[0] += float(avg_ms or 0) * count
                weighted[1] += count
            for feature, (total_ms, count) in totals.items():
                latency.add_metric([feature], total_ms / count)
            yield calls
            yield latency


def register_platform_collector() -> None:
    try:
        REGISTRY.register(PlatformCollector())
    except ValueError:
        pass  # already registered (app re-created in the same process)
