"""Numbers behind the dashboard, the analytics page and the admin page."""

import json
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

import redis
from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.core.cache import get_redis
from app.core.config import settings
from app.core.storage import get_storage
from app.core.vector_db import get_vector_store
from app.models.chat import ChatMessage, ChatSession
from app.models.compare import Comparison
from app.models.literature_review import LiteratureReview
from app.models.paper import (
    FAILED,
    IN_PROGRESS,
    READY,
    Collection,
    Paper,
    ProcessingJob,
    ReadingEvent,
)
from app.models.research_gap import GapReport, ResearchGap
from app.models.search import SearchHistory
from app.models.usage import AIUsage
from app.models.user import User
from app.models.workspace import Note, ResearchProject
from app.services.graph_service import frequency, missing_works

ERROR_LOG_KEY = "errors:recent"


def _count(db: Session, table, user_id: UUID, *conditions) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(table)
            .where(table.user_id == user_id, *conditions)
        )
        or 0
    )


def _daily(db: Session, table, user_id: UUID, days: int, value=None) -> list[dict]:
    """A gap-free series with one entry per day."""
    today = datetime.now(UTC).date()
    start = today - timedelta(days=days - 1)
    day = cast(func.timezone("UTC", table.created_at), Date)
    measure = func.count() if value is None else func.coalesce(func.sum(value), 0)
    found: dict[date, int] = dict(
        db.execute(
            select(day, measure).where(table.user_id == user_id, day >= start).group_by(day)
        ).all()
    )
    return [
        {"date": d.isoformat(), "value": int(found.get(d, 0))}
        for d in (start + timedelta(days=i) for i in range(days))
    ]


def _questions_per_day(db: Session, user_id: UUID, days: int) -> list[dict]:
    today = datetime.now(UTC).date()
    start = today - timedelta(days=days - 1)
    day = cast(func.timezone("UTC", ChatMessage.created_at), Date)
    found = dict(
        db.execute(
            select(day, func.count())
            .join(ChatSession, ChatSession.id == ChatMessage.session_id)
            .where(ChatSession.user_id == user_id, ChatMessage.role == "user", day >= start)
            .group_by(day)
        ).all()
    )
    return [
        {"date": d.isoformat(), "value": int(found.get(d, 0))}
        for d in (start + timedelta(days=i) for i in range(days))
    ]


def dashboard(db: Session, user_id: UUID) -> dict[str, Any]:
    questions = (
        db.scalar(
            select(func.count())
            .select_from(ChatMessage)
            .join(ChatSession, ChatSession.id == ChatMessage.session_id)
            .where(ChatSession.user_id == user_id, ChatMessage.role == "user")
        )
        or 0
    )
    gaps = (
        db.scalar(
            select(func.count())
            .select_from(ResearchGap)
            .join(GapReport, GapReport.id == ResearchGap.report_id)
            .where(GapReport.user_id == user_id)
        )
        or 0
    )
    statuses = dict(
        db.execute(
            select(Paper.processing_status, func.count())
            .where(Paper.user_id == user_id)
            .group_by(Paper.processing_status)
        ).all()
    )
    reading_seconds = db.scalar(
        select(func.coalesce(func.sum(ReadingEvent.seconds), 0)).where(
            ReadingEvent.user_id == user_id
        )
    )
    storage = db.scalar(
        select(func.coalesce(func.sum(Paper.file_size), 0)).where(Paper.user_id == user_id)
    )

    def recent(table, *columns, limit=5):
        order = table.created_at.desc()
        rows = db.execute(
            select(table.id, table.created_at, *columns)
            .where(table.user_id == user_id)
            .order_by(order)
            .limit(limit)
        )
        return [dict(r._mapping) for r in rows]

    return {
        "stats": {
            "papers": sum(statuses.values()),
            "papers_ready": statuses.get(READY, 0),
            "papers_processing": sum(statuses.get(s, 0) for s in IN_PROGRESS),
            "papers_failed": statuses.get(FAILED, 0),
            "ai_queries": questions,
            "collections": _count(db, Collection, user_id),
            "reviews": _count(db, LiteratureReview, user_id),
            "comparisons": _count(db, Comparison, user_id),
            "projects": _count(db, ResearchProject, user_id),
            "notes": _count(db, Note, user_id),
            "research_gaps": gaps,
            "reading_seconds": int(reading_seconds),
            "storage_bytes": int(storage),
        },
        "activity": {
            "uploads": _daily(db, Paper, user_id, 30),
            "reading_seconds": _daily(
                db, ReadingEvent, user_id, 30, value=ReadingEvent.seconds
            ),
            "ai_queries": _questions_per_day(db, user_id, 30),
        },
        "topics": frequency(db, user_id, "topics", 8),
        "recent_papers": recent(
            Paper, Paper.title, Paper.authors, Paper.year, Paper.processing_status
        ),
        "recent_chats": recent(ChatSession, ChatSession.title),
        "recent_reviews": recent(
            LiteratureReview, LiteratureReview.title, LiteratureReview.status
        ),
        "recent_searches": recent(SearchHistory, SearchHistory.query),
        "insights": insights(db, user_id),
    }


def insights(db: Session, user_id: UUID) -> dict[str, Any]:
    topics = frequency(db, user_id, "topics", 12)
    leading = [t["name"] for t in topics[:3]]
    return {
        "frequent_topics": leading,
        # Present in the library but barely covered, so worth a closer look.
        "suggested_topics": [t["name"] for t in topics[3:] if t["count"] == 1][:4],
        "suggested_reading": missing_works(db, user_id, 5),
        "favorite_authors": top_authors(db, user_id, 5),
    }


def top_authors(db: Session, user_id: UUID, limit: int) -> list[dict[str, Any]]:
    counts: Counter[str] = Counter()
    for (authors,) in db.execute(
        select(Paper.authors).where(Paper.user_id == user_id, Paper.authors.is_not(None))
    ):
        counts.update({a.strip() for a in authors.split(",") if a.strip()})
    return [{"name": name, "count": count} for name, count in counts.most_common(limit)]


def analytics(db: Session, user_id: UUID, days: int) -> dict[str, Any]:
    since = datetime.now(UTC) - timedelta(days=days)
    years = db.execute(
        select(Paper.year, func.count())
        .where(Paper.user_id == user_id, Paper.year.is_not(None))
        .group_by(Paper.year)
        .order_by(Paper.year)
    )
    usage = db.execute(
        select(
            AIUsage.feature,
            func.count(),
            func.avg(AIUsage.latency_ms),
            func.count().filter(AIUsage.success.is_(False)),
        )
        .where(AIUsage.user_id == user_id, AIUsage.created_at >= since)
        .group_by(AIUsage.feature)
        .order_by(func.count().desc())
    )
    most_read = db.execute(
        select(Paper.id, Paper.title, func.sum(ReadingEvent.seconds).label("seconds"))
        .join(ReadingEvent, ReadingEvent.paper_id == Paper.id)
        .where(Paper.user_id == user_id, ReadingEvent.created_at >= since)
        .group_by(Paper.id)
        .order_by(func.sum(ReadingEvent.seconds).desc())
        .limit(8)
    )
    searches = db.execute(
        select(SearchHistory.query, SearchHistory.result_count, SearchHistory.created_at)
        .where(SearchHistory.user_id == user_id, SearchHistory.created_at >= since)
        .order_by(SearchHistory.created_at.desc())
        .limit(15)
    )
    return {
        "days": days,
        "reading_seconds": _daily(
            db, ReadingEvent, user_id, days, value=ReadingEvent.seconds
        ),
        "uploads": _daily(db, Paper, user_id, days),
        "ai_queries": _questions_per_day(db, user_id, days),
        "ai_usage": [
            {
                "feature": feature,
                "requests": count,
                "avg_latency_ms": round(float(latency or 0)),
                "failures": failures,
            }
            for feature, count, latency, failures in usage
        ],
        "publication_years": [{"name": str(y), "count": c} for y, c in years],
        "topics": frequency(db, user_id, "topics"),
        "methods": frequency(db, user_id, "methods"),
        "datasets": frequency(db, user_id, "datasets"),
        "authors": top_authors(db, user_id, 10),
        "most_read": [
            {"paper_id": r.id, "title": r.title, "seconds": int(r.seconds)}
            for r in most_read
        ],
        "recent_searches": [dict(r._mapping) for r in searches],
        "insights": insights(db, user_id),
    }


# --- Admin -----------------------------------------------------------------------------


def service_health(db: Session) -> dict[str, str]:
    """ "ok", or the kind of error, for every service the platform depends on."""
    checks = {
        "database": lambda: db.execute(select(1)),
        "redis": lambda: get_redis().ping(),
        "vector_store": lambda: get_vector_store().ping(),
        "object_storage": lambda: get_storage().ping(),
    }
    result = {}
    for name, check in checks.items():
        try:
            check()
            result[name] = "ok"
        except Exception as exc:
            result[name] = f"error: {type(exc).__name__}"
    return result


def record_error(path: str, method: str, request_id: str | None, error: str) -> None:
    """Keep the latest unexpected API errors for the admin page."""
    entry = {
        "time": datetime.now(UTC).isoformat(),
        "source": f"{method} {path}",
        "request_id": request_id,
        "error": error[:300],
    }
    try:
        client = get_redis()
        client.lpush(ERROR_LOG_KEY, json.dumps(entry))
        client.ltrim(ERROR_LOG_KEY, 0, 99)
    except redis.RedisError:
        pass  # the error itself has already been logged


def _recent_errors(db: Session) -> list[dict[str, Any]]:
    entries = []
    try:
        entries = [json.loads(e) for e in get_redis().lrange(ERROR_LOG_KEY, 0, 24)]
    except redis.RedisError:
        pass
    failed = db.execute(
        select(ProcessingJob.id, ProcessingJob.error, ProcessingJob.finished_at)
        .where(ProcessingJob.status == "failed")
        .order_by(ProcessingJob.finished_at.desc().nulls_last())
        .limit(25)
    )
    entries += [
        {
            "time": finished.isoformat() if finished else None,
            "source": "document pipeline",
            "request_id": str(job_id),
            "error": (error or "")[:300],
        }
        for job_id, error, finished in failed
    ]
    entries.sort(key=lambda e: e["time"] or "", reverse=True)
    return entries[:30]


def admin_metrics(db: Session) -> dict[str, Any]:
    now = datetime.now(UTC)
    week, day = now - timedelta(days=7), now - timedelta(days=1)

    def total(stmt) -> int:
        return int(db.scalar(stmt) or 0)

    jobs = dict(
        db.execute(
            select(ProcessingJob.status, func.count()).group_by(ProcessingJob.status)
        ).all()
    )
    average = db.scalar(
        select(
            func.avg(
                func.extract("epoch", ProcessingJob.finished_at - ProcessingJob.started_at)
            )
        ).where(ProcessingJob.status == "completed", ProcessingJob.finished_at >= week)
    )
    usage = db.execute(
        select(
            AIUsage.provider,
            AIUsage.model,
            func.count(),
            func.avg(AIUsage.latency_ms),
            func.count().filter(AIUsage.success.is_(False)),
        )
        .where(AIUsage.created_at >= week)
        .group_by(AIUsage.provider, AIUsage.model)
    )
    try:
        queue_length = get_redis().llen("celery")
    except redis.RedisError:
        queue_length = None
    return {
        "health": service_health(db),
        "queue_length": queue_length,
        "jobs": {
            "by_status": jobs,
            "avg_duration_seconds": round(float(average or 0), 1),
        },
        "storage": {
            "files": total(
                select(func.count()).select_from(Paper).where(Paper.file_path.is_not(None))
            ),
            "bytes": total(select(func.sum(Paper.file_size))),
        },
        "ai": {
            "provider": settings.LLM_PROVIDER,
            "last_7_days": [
                {
                    "provider": provider,
                    "model": model,
                    "requests": count,
                    "avg_latency_ms": round(float(latency or 0)),
                    "failures": failures,
                }
                for provider, model, count, latency, failures in usage
            ],
        },
        "users": {
            "total": total(select(func.count()).select_from(User)),
            "active": total(
                select(func.count()).select_from(User).where(User.is_active.is_(True))
            ),
            "new_7_days": total(
                select(func.count()).select_from(User).where(User.created_at >= week)
            ),
        },
        "papers": {
            "total": total(select(func.count()).select_from(Paper)),
            "new_24_hours": total(
                select(func.count()).select_from(Paper).where(Paper.created_at >= day)
            ),
        },
        "errors": _recent_errors(db),
    }
