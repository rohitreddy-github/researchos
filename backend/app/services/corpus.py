"""Builds the input of the Research Gap engine from stored knowledge."""

from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.ai.gaps import ClaimFact, Evidence, PaperFacts
from app.ai.text import strip_reference_marks, truncate
from app.core.vector_db import get_vector_store
from app.models.paper import Paper
from app.services.dossier import Dossier, load_dossiers, load_references


def load_facts(
    db: Session, papers: Sequence[Paper]
) -> tuple[list[PaperFacts], list[Dossier]]:
    dossiers = load_dossiers(db, papers)
    ids = [p.id for p in papers]
    vectors = get_vector_store().paper_vectors([str(i) for i in ids])
    references = load_references(db, ids)
    return [
        _facts(d, vectors.get(str(d.paper.id)), references[d.paper.id]) for d in dossiers
    ], dossiers


def _facts(d: Dossier, vector, references: set[str]) -> PaperFacts:
    paper = d.paper

    def evidence(row) -> Evidence:
        return Evidence(
            paper_id=str(paper.id),
            title=paper.title,
            page=row.page,
            text=truncate(
                strip_reference_marks(row.evidence or row.description or ""), 600
            ),
        )

    def named(rows: list) -> dict[str, Evidence]:
        return {r.name: evidence(r) for r in rows if r.evidence}

    summary = d.profile.summary if d.profile else None
    return PaperFacts(
        id=str(paper.id),
        title=paper.title,
        year=paper.year,
        text=" ".join(
            filter(None, [paper.title, paper.keywords, paper.abstract or summary])
        ),
        vector=vector,
        tasks=d.tasks,
        keywords=[k.strip() for k in (paper.keywords or "").split(",") if k.strip()][:8],
        methods=named(d.methods),
        datasets=named(d.datasets),
        metrics=named(d.metrics),
        contributions=[evidence(r) for r in d.contributions],
        limitations=[evidence(r) for r in d.limitations],
        future_work=[evidence(r) for r in d.future_work],
        claims=[ClaimFact(c.winner, c.loser, evidence(c)) for c in d.claims],
        references=references,
    )
