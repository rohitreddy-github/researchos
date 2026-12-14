"""Everything the system has extracted about a set of papers, loaded in a few queries."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import (
    PaperClaim,
    PaperContribution,
    PaperDataset,
    PaperEntity,
    PaperFutureWork,
    PaperLimitation,
    PaperMethod,
    PaperMetric,
    PaperProfile,
)
from app.models.paper import DocumentChunk, Paper, PaperReference


@dataclass
class Dossier:
    paper: Paper
    profile: PaperProfile | None = None
    entities: list[PaperEntity] = field(default_factory=list)
    methods: list[PaperMethod] = field(default_factory=list)
    datasets: list[PaperDataset] = field(default_factory=list)
    metrics: list[PaperMetric] = field(default_factory=list)
    contributions: list[PaperContribution] = field(default_factory=list)
    limitations: list[PaperLimitation] = field(default_factory=list)
    future_work: list[PaperFutureWork] = field(default_factory=list)
    claims: list[PaperClaim] = field(default_factory=list)

    @property
    def tasks(self) -> list[str]:
        return [e.name for e in self.entities if e.label == "TASK"]


_TABLES: dict[str, Any] = {
    "entities": PaperEntity,
    "methods": PaperMethod,
    "datasets": PaperDataset,
    "metrics": PaperMetric,
    "contributions": PaperContribution,
    "limitations": PaperLimitation,
    "future_work": PaperFutureWork,
    "claims": PaperClaim,
}


def load_dossiers(db: Session, papers: Sequence[Paper]) -> list[Dossier]:
    dossiers = {p.id: Dossier(p) for p in papers}
    for attribute, table in _TABLES.items():
        for row in db.scalars(select(table).where(table.paper_id.in_(dossiers))):
            getattr(dossiers[row.paper_id], attribute).append(row)
    for profile in db.scalars(
        select(PaperProfile).where(PaperProfile.paper_id.in_(dossiers))
    ):
        dossiers[profile.paper_id].profile = profile
    return list(dossiers.values())


def load_references(db: Session, paper_ids: Sequence[UUID]) -> dict[UUID, set[str]]:
    """What each paper cites, as keys that are equal when two papers cite the same work."""
    cited: dict[UUID, set[str]] = defaultdict(set)
    for paper_id, doi, key in db.execute(
        select(PaperReference.paper_id, PaperReference.doi, PaperReference.title_key).where(
            PaperReference.paper_id.in_(paper_ids)
        )
    ):
        if key or doi:
            cited[paper_id].add(key or doi)
    return cited


# Sections that say the most about a paper, in order of usefulness.
_KEY_SECTIONS = (
    "Abstract",
    "Conclusion",
    "Results",
    "Methods",
    "Limitations",
    "Training",
    "Architecture",
    "Experiments",
    "Discussion",
    "Introduction",
    "Future Work",
    "Data",
)


def key_chunks(db: Session, paper_id: UUID, limit: int) -> list[DocumentChunk]:
    """A small, varied selection of passages that represents the whole paper."""
    chunks = list(
        db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.paper_id == paper_id)
            .order_by(DocumentChunk.chunk_index)
        )
    )
    if len(chunks) <= limit:
        return chunks
    by_section: dict[str | None, list[DocumentChunk]] = defaultdict(list)
    for chunk in chunks:
        by_section[chunk.section].append(chunk)

    picked: dict[UUID, DocumentChunk] = {}
    for depth in range(2):
        for section in _KEY_SECTIONS:
            pool = by_section.get(section, [])
            if depth < len(pool) and len(picked) < limit:
                picked[pool[depth].id] = pool[depth]
    if len(picked) < limit:  # headings were not recognised; sample evenly instead
        rest = [c for c in chunks if c.id not in picked]
        step = max(1, len(rest) // (limit - len(picked)))
        for chunk in rest[::step][: limit - len(picked)]:
            picked[chunk.id] = chunk
    return sorted(picked.values(), key=lambda c: c.chunk_index)
