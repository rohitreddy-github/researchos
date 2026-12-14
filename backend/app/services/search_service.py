import time
from collections import defaultdict
from uuid import UUID

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.text import normalize_key, truncate
from app.core.cache import cached
from app.core.metrics import SEARCH_LATENCY
from app.core.vector_db import get_vector_store
from app.models.knowledge import PaperDataset, PaperEntity, PaperMethod
from app.models.paper import READY, Paper
from app.models.search import SearchHistory
from app.repositories import paper_repo
from app.repositories.paper_repo import PaperFilter
from app.services.retrieval import query_terms, retrieve

_HISTORY_LIMIT = 200
_MAX_RESULTS = 50


def search(
    db: Session, user_id: UUID, query: str, filters: PaperFilter, limit: int, offset: int
) -> dict:
    """Search the library, grouping matching passages by paper."""
    started = time.perf_counter()
    params = {"query": query.strip(), "filters": vars(filters)}
    results = cached(
        user_id, "search", params, lambda: _ranked_papers(db, user_id, query, filters)
    )
    if offset == 0:
        _remember(db, user_id, query, len(results))
    SEARCH_LATENCY.observe(time.perf_counter() - started)
    return {
        "query": query,
        "total": len(results),
        "terms": query_terms(query),
        "took_ms": round((time.perf_counter() - started) * 1000),
        "results": results[offset : offset + limit],
    }


def _ranked_papers(
    db: Session, user_id: UUID, query: str, filters: PaperFilter
) -> list[dict]:
    papers = {
        p.id: p
        for p in db.scalars(paper_repo.filtered(user_id, filters))
        if p.processing_status == READY
    }
    passages = retrieve(db, query, list(papers), limit=60, rerank=False)
    # One strong passage matters more than many weak ones, but extra matches help a bit.
    grouped = defaultdict(list)
    for passage in passages:
        grouped[passage.paper_id].append(passage)

    needle = normalize_key(query)
    results = []
    for paper_id, matches in grouped.items():
        paper = papers[paper_id]
        score = matches[0].score + 0.02 * min(3, len(matches) - 1)
        if needle and needle in normalize_key(paper.title):
            score += 0.15
        results.append(
            {
                "paper_id": str(paper.id),
                "title": paper.title,
                "authors": paper.authors,
                "year": paper.year,
                "venue": paper.journal or paper.conference,
                "tags": paper.tags,
                "is_favorite": bool(paper.is_favorite),
                "score": round(min(1.0, score), 4),
                "matches": [
                    {
                        "chunk_id": str(m.chunk_id),
                        "page": m.page,
                        "section": m.section,
                        "text": truncate(m.text, 700),
                        "semantic": round(m.semantic, 4),
                        "keyword": round(m.keyword, 4),
                    }
                    for m in matches[:3]
                ],
            }
        )
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:_MAX_RESULTS]


def _remember(db: Session, user_id: UUID, query: str, result_count: int) -> None:
    """Store a search, moving a repeated query to the top instead of duplicating it."""
    db.execute(
        delete(SearchHistory).where(
            SearchHistory.user_id == user_id, SearchHistory.query == query
        )
    )
    db.add(SearchHistory(user_id=user_id, query=query, result_count=result_count))
    db.flush()
    keep = (
        select(SearchHistory.id)
        .where(SearchHistory.user_id == user_id)
        .order_by(SearchHistory.created_at.desc())
        .limit(_HISTORY_LIMIT)
    )
    db.execute(
        delete(SearchHistory).where(
            SearchHistory.user_id == user_id, SearchHistory.id.not_in(keep)
        )
    )
    db.commit()


def related_papers(db: Session, paper: Paper, limit: int = 6) -> list[dict]:
    """Library papers similar in content, with the methods and datasets they share."""
    return cached(
        paper.user_id,
        "related",
        {"paper": paper.id, "limit": limit},
        lambda: _related(db, paper, limit),
    )


def _related(db: Session, paper: Paper, limit: int) -> list[dict]:
    others = {
        p.id: p
        for p in db.scalars(
            select(Paper).where(
                Paper.user_id == paper.user_id,
                Paper.id != paper.id,
                Paper.processing_status == READY,
            )
        )
    }
    if not others or paper.processing_status != READY:
        return []
    vectors = get_vector_store().paper_vectors([str(paper.id), *map(str, others)])
    own = vectors.get(str(paper.id))
    if own is None:
        return []

    names: dict[UUID, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for kind, table in (
        ("methods", PaperMethod),
        ("datasets", PaperDataset),
        ("topics", PaperEntity),
    ):
        stmt = select(table.paper_id, table.name).where(
            table.paper_id.in_([paper.id, *others])
        )
        if table is PaperEntity:
            stmt = stmt.where(table.label == "TASK")
        for paper_id, name in db.execute(stmt):
            names[paper_id][kind].add(name)

    results = []
    for paper_id, other in others.items():
        vector = vectors.get(str(paper_id))
        if vector is None:
            continue
        shared = {
            kind: sorted(names[paper.id][kind] & names[paper_id][kind])[:5]
            for kind in ("methods", "datasets", "topics")
        }
        similarity = float(np.dot(own, vector))
        overlap = min(1.0, sum(len(v) for v in shared.values()) / 6)
        results.append(
            {
                "paper_id": str(paper_id),
                "title": other.title,
                "authors": other.authors,
                "year": other.year,
                "similarity": round(similarity, 4),
                "score": round(0.8 * similarity + 0.2 * overlap, 4),
                "shared": shared,
            }
        )
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:limit]
