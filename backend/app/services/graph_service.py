"""Knowledge graph and citation network of a user's library."""

from collections import Counter, defaultdict
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.knowledge import PaperDataset, PaperEntity, PaperMethod
from app.models.paper import Paper, PaperReference
from app.services.dossier import load_dossiers

NODE_TYPES = ("author", "method", "dataset", "topic", "organization", "venue")
_RELATIONS = {
    "author": "written by",
    "method": "uses",
    "dataset": "evaluated on",
    "topic": "studies",
    "organization": "affiliated with",
    "venue": "published in",
}


def knowledge_graph(
    db: Session, papers: Sequence[Paper], types: Sequence[str], max_nodes: int
) -> dict:
    """Papers connected through the authors, methods, datasets and topics they share.

    When there are more entities than fit, those shared by the most papers are kept.
    """
    links: dict[tuple[str, str], set[str]] = defaultdict(set)
    for d in load_dossiers(db, papers):
        paper = d.paper
        found = {
            "author": [a.strip() for a in (paper.authors or "").split(",") if a.strip()],
            "method": [m.name for m in d.methods],
            "dataset": [x.name for x in d.datasets],
            "topic": d.tasks,
            "organization": [e.name for e in d.entities if e.label == "ORG"],
            "venue": [v for v in (paper.journal or paper.conference,) if v],
        }
        for kind in types:
            for name in found[kind]:
                links[(kind, name)].add(str(paper.id))

    ranked = sorted(links.items(), key=lambda e: (-len(e[1]), e[0]))
    room = max(0, max_nodes - len(papers))
    nodes = [
        {
            "id": f"paper:{p.id}",
            "type": "paper",
            "label": p.title,
            "paper_id": str(p.id),
            "year": p.year,
            "degree": 0,
        }
        for p in papers
    ]
    degree: Counter[str] = Counter()
    edges = []
    for (kind, name), paper_ids in ranked[:room]:
        node_id = f"{kind}:{name}"
        nodes.append({"id": node_id, "type": kind, "label": name, "degree": len(paper_ids)})
        for paper_id in sorted(paper_ids):
            degree[f"paper:{paper_id}"] += 1
            edges.append(
                {
                    "source": f"paper:{paper_id}",
                    "target": node_id,
                    "relation": _RELATIONS[kind],
                }
            )
    for node in nodes[: len(papers)]:
        node["degree"] = degree[node["id"]]
    return {
        "nodes": nodes,
        "edges": edges,
        "total_entities": len(ranked),
        "shown_entities": min(room, len(ranked)),
    }


def citation_graph(db: Session, user_id: UUID, min_citations: int = 2) -> dict:
    """Citations between library papers, plus outside works that several of them cite."""
    papers = {p.id: p for p in db.scalars(select(Paper).where(Paper.user_id == user_id))}
    references = db.scalars(
        select(PaperReference).where(PaperReference.paper_id.in_(papers))
    ).all()

    edges: set[tuple[str, str]] = set()
    external: dict[str, list[PaperReference]] = defaultdict(list)
    for ref in references:
        if ref.matched_paper_id in papers:
            edges.add((str(ref.paper_id), str(ref.matched_paper_id)))
        elif key := ref.title_key or ref.doi:
            external[key].append(ref)

    nodes = [
        {
            "id": str(p.id),
            "type": "library",
            "title": p.title,
            "authors": p.authors,
            "year": p.year,
            "doi": p.doi,
        }
        for p in papers.values()
    ]
    ranked = sorted(
        ((k, refs) for k, refs in external.items()),
        key=lambda e: -len({r.paper_id for r in e[1]}),
    )
    for key, refs in ranked[:80]:
        citing = {r.paper_id for r in refs}
        if len(citing) < min_citations:
            break
        best = max(refs, key=lambda r: (bool(r.title), bool(r.doi), bool(r.year)))
        node_id = f"external:{key}"
        nodes.append(
            {
                "id": node_id,
                "type": "external",
                "title": best.title or best.raw_text[:200],
                "authors": best.authors,
                "year": best.year,
                "doi": best.doi,
            }
        )
        edges.update((str(paper_id), node_id) for paper_id in citing)

    cited = Counter(target for _, target in edges)
    citing_count = Counter(source for source, _ in edges)
    for node in nodes:
        node["cited_by"] = cited[node["id"]]
        node["cites"] = citing_count[node["id"]]
    return {
        "nodes": nodes,
        "edges": [{"source": s, "target": t} for s, t in sorted(edges)],
        "reference_count": len(references),
    }


def missing_works(db: Session, user_id: UUID, limit: int = 8) -> list[dict]:
    """Works that several library papers cite but that are not in the library."""
    key = func.coalesce(PaperReference.title_key, PaperReference.doi)
    citing = func.count(func.distinct(PaperReference.paper_id))
    rows = db.execute(
        select(
            func.max(PaperReference.title).label("title"),
            func.max(PaperReference.authors).label("authors"),
            func.max(PaperReference.year).label("year"),
            func.max(PaperReference.doi).label("doi"),
            citing.label("cited_by"),
        )
        .join(Paper, Paper.id == PaperReference.paper_id)
        .where(
            Paper.user_id == user_id,
            PaperReference.matched_paper_id.is_(None),
            PaperReference.title.is_not(None),
        )
        .group_by(key)
        .having(citing >= 2)
        .order_by(citing.desc(), func.max(PaperReference.year).desc().nulls_last())
        .limit(limit)
    )
    return [dict(r._mapping) for r in rows]


def paper_citations(db: Session, paper: Paper) -> dict:
    references = db.scalars(
        select(PaperReference)
        .where(PaperReference.paper_id == paper.id)
        .order_by(PaperReference.order_index)
    ).all()
    cited_by = db.execute(
        select(Paper.id, Paper.title, Paper.authors, Paper.year)
        .join(PaperReference, PaperReference.paper_id == Paper.id)
        .where(PaperReference.matched_paper_id == paper.id, Paper.user_id == paper.user_id)
        .distinct()
    )
    return {
        "references": [
            {
                "index": r.order_index + 1,
                "raw_text": r.raw_text,
                "title": r.title,
                "authors": r.authors,
                "year": r.year,
                "doi": r.doi,
                "paper_id": r.matched_paper_id,
            }
            for r in references
        ],
        "cited_by": [
            {"paper_id": r.id, "title": r.title, "authors": r.authors, "year": r.year}
            for r in cited_by
        ],
    }


def frequency(
    db: Session, user_id: UUID, kind: str, limit: int = 10
) -> list[dict[str, int | str]]:
    """How many of the user's papers mention each topic, method or dataset."""
    table = {"topics": PaperEntity, "methods": PaperMethod, "datasets": PaperDataset}[kind]
    count = func.count(func.distinct(table.paper_id))
    stmt = (
        select(table.name, count)
        .join(Paper, Paper.id == table.paper_id)
        .where(Paper.user_id == user_id)
        .group_by(table.name)
        .order_by(count.desc(), table.name)
        .limit(limit)
    )
    if table is PaperEntity:
        stmt = stmt.where(table.label == "TASK")
    return [{"name": name, "count": total} for name, total in db.execute(stmt)]
