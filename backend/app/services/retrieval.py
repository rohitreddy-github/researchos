"""Hybrid retrieval shared by search, chat, comparison and literature reviews.

Dense vectors and PostgreSQL full-text search each propose passages. Their scores are
blended with publication recency and the user's favourites, and a cross-encoder then
re-orders the best candidates when one is enabled.
"""

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import zip_longest
from uuid import UUID

from sqlalchemy import Float, and_, cast, func, select
from sqlalchemy.orm import Session

from app.ai.embeddings import get_embedder, get_reranker
from app.ai.text import STOPWORDS
from app.core.config import settings
from app.core.logging import get_logger
from app.core.vector_db import get_vector_store
from app.models.knowledge import PaperDataset, PaperFutureWork, PaperLimitation
from app.models.paper import DocumentChunk, Paper

logger = get_logger(__name__)

Statements = type[PaperLimitation] | type[PaperFutureWork] | type[PaperDataset]
_STATEMENT_NAMES: dict[Statements, str] = {
    PaperLimitation: "Limitation",
    PaperFutureWork: "Future work",
    PaperDataset: "Dataset",
}

_SEMANTIC, _KEYWORD, _RECENCY, _RELEVANCE_TO_USER = 0.65, 0.25, 0.06, 0.04


@dataclass
class Passage:
    chunk_id: UUID
    paper_id: UUID
    title: str
    authors: str | None
    year: int | None
    page: int | None
    section: str | None
    text: str
    semantic: float  # cosine similarity, 0-1
    keyword: float  # full-text rank, scaled so that the best match is 1
    score: float  # final relevance, 0-1
    # Sentences that were recognised as, for example, a limitation of the paper.
    stated: list[str] = field(default_factory=list)
    stated_as: str = ""


def retrieve(
    db: Session,
    query: str,
    paper_ids: Sequence[UUID],
    limit: int | None = None,
    *,
    rerank: bool = True,
) -> list[Passage]:
    """The passages of ``paper_ids`` that best match ``query``, best first."""
    limit = limit or settings.RETRIEVAL_TOP_K
    if not paper_ids or not query.strip():
        return []
    pool = max(limit * 2, 30)
    semantic = _semantic_scores(query, paper_ids, pool)
    keyword = _keyword_scores(db, query, paper_ids, pool)

    rows = db.execute(
        select(DocumentChunk, Paper)
        .join(Paper, Paper.id == DocumentChunk.paper_id)
        .where(
            DocumentChunk.id.in_(semantic.keys() | keyword.keys()),
            Paper.id.in_(paper_ids),
        )
    ).all()
    passages = [
        _passage(chunk, paper, semantic.get(chunk.id, 0.0), keyword.get(chunk.id, 0.0))
        for chunk, paper in rows
    ]
    passages.sort(key=lambda p: p.score, reverse=True)
    if rerank:
        passages = _rerank(query, passages[:pool])
    return passages[:limit]


_KEY_SECTIONS = ("Abstract", "Conclusion", "Introduction", "Results", "Discussion")


def key_passages(db: Session, paper_ids: Sequence[UUID], limit: int) -> list[Passage]:
    """The passages that sum up each paper, for questions about papers as a whole.

    Every paper contributes its abstract before any paper contributes a second passage.
    """
    rows = db.execute(
        select(DocumentChunk, Paper)
        .join(Paper, Paper.id == DocumentChunk.paper_id)
        .where(Paper.id.in_(paper_ids))
        .order_by(Paper.title, DocumentChunk.chunk_index)
    ).all()
    by_paper: dict[UUID, list[Passage]] = {}
    for chunk, paper in rows:
        by_paper.setdefault(paper.id, []).append(_passage(chunk, paper, 1.0, 1.0))
    order = {name: rank for rank, name in enumerate(_KEY_SECTIONS)}
    for passages in by_paper.values():
        passages.sort(key=lambda p: order.get(p.section or "", len(order)))
    return _in_turns(by_paper, limit)


def stated_passages(
    db: Session, table: Statements, paper_ids: Sequence[UUID], limit: int
) -> list[Passage]:
    """The passages in which such a statement was recognised when the paper was read."""
    rows = db.execute(
        select(table.evidence, DocumentChunk, Paper)
        .join(Paper, Paper.id == table.paper_id)
        .join(
            DocumentChunk,
            and_(
                DocumentChunk.paper_id == table.paper_id,
                func.strpos(DocumentChunk.chunk_text, table.evidence) > 0,
            ),
        )
        .where(Paper.id.in_(paper_ids), table.evidence != "")
        .order_by(Paper.title, DocumentChunk.chunk_index)
    ).all()
    by_paper: dict[UUID, list[Passage]] = {}
    seen: set[tuple[UUID, str]] = set()
    for evidence, chunk, paper in rows:
        if (paper.id, evidence) in seen:  # chunks overlap
            continue
        seen.add((paper.id, evidence))
        passages = by_paper.setdefault(paper.id, [])
        if not passages or passages[-1].chunk_id != chunk.id:
            passages.append(_passage(chunk, paper, 1.0, 1.0))
            passages[-1].stated_as = _STATEMENT_NAMES[table]
        passages[-1].stated.append(evidence)
    return _in_turns(by_paper, limit)


def _in_turns(by_paper: dict[UUID, list[Passage]], limit: int) -> list[Passage]:
    """The first passage of every paper, then the second of every paper, and so on."""
    rounds = zip_longest(*by_paper.values())
    return [p for passages in rounds for p in passages if p is not None][:limit]


def _passage(
    chunk: DocumentChunk, paper: Paper, semantic: float, keyword: float
) -> Passage:
    return Passage(
        chunk_id=chunk.id,
        paper_id=paper.id,
        title=paper.title,
        authors=paper.authors,
        year=paper.year,
        page=chunk.page,
        section=chunk.section,
        text=chunk.chunk_text,
        semantic=semantic,
        keyword=keyword,
        score=blend(semantic, keyword, paper.year, bool(paper.is_favorite)),
    )


def blend(semantic: float, keyword: float, year: int | None, favorite: bool) -> float:
    age = max(0, datetime.now(UTC).year - year) if year else 10
    return (
        _SEMANTIC * semantic
        + _KEYWORD * keyword
        + _RECENCY * math.exp(-age / 8)
        + _RELEVANCE_TO_USER * favorite
    )


def _semantic_scores(
    query: str, paper_ids: Sequence[UUID], limit: int
) -> dict[UUID, float]:
    embedder = get_embedder()
    store = get_vector_store()
    store.ensure_collection(embedder.dimension)
    hits = store.search(
        embedder.embed_query(query).tolist(), [str(i) for i in paper_ids], limit
    )
    return {UUID(h.chunk_id): max(0.0, min(1.0, h.score)) for h in hits}


def query_terms(query: str) -> list[str]:
    """The meaningful words of a query, safe to use in a tsquery."""
    words = re.findall(r"[^\W_]+", query.lower())
    return list(dict.fromkeys(w for w in words if w not in STOPWORDS))[:30]


def _keyword_scores(
    db: Session, query: str, paper_ids: Sequence[UUID], limit: int
) -> dict[UUID, float]:
    terms = query_terms(query)
    if not terms:
        return {}
    # Any term may match; ts_rank_cd favours passages that contain more of them.
    tsquery = func.to_tsquery("english", " | ".join(terms))
    tsvector = func.to_tsvector("english", DocumentChunk.chunk_text)
    rank = cast(func.ts_rank_cd(tsvector, tsquery, 1), Float).label("rank")
    rows = db.execute(
        select(DocumentChunk.id, rank)
        .where(DocumentChunk.paper_id.in_(paper_ids), tsvector.op("@@")(tsquery))
        .order_by(rank.desc())
        .limit(limit)
    ).all()
    best = max((r.rank for r in rows), default=0)
    return {r.id: r.rank / best for r in rows} if best > 0 else {}


def _rerank(query: str, passages: list[Passage]) -> list[Passage]:
    reranker = get_reranker()
    if reranker is None or len(passages) < 2:
        return passages
    try:
        scores = reranker.score(query, [p.text for p in passages])
    except Exception as exc:  # ranking is an improvement, never a requirement
        logger.warning("Re-ranking failed", extra={"error": str(exc)})
        return passages
    for passage, score in zip(passages, scores, strict=True):
        passage.score = 0.65 * score + 0.35 * passage.score
    return sorted(passages, key=lambda p: p.score, reverse=True)


def spread_over_papers(
    passages: Sequence[Passage], limit: int, per_paper: int
) -> list[Passage]:
    """Limit how many passages one paper contributes, keeping the order by relevance."""
    counts: dict[UUID, int] = {}
    picked = []
    for passage in passages:
        if counts.get(passage.paper_id, 0) < per_paper:
            counts[passage.paper_id] = counts.get(passage.paper_id, 0) + 1
            picked.append(passage)
        if len(picked) == limit:
            break
    return picked
