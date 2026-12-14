"""Research Gap Discovery Engine.

Gaps are found with statistics over structured facts, not by asking a model to invent
them: topic clusters, trends, coverage, recurring limitations and contradictions each
produce candidates, and every candidate carries the sentences that support it.

All conclusions are relative to the indexed papers. Nothing here claims that an idea is
new to the world.
"""

import math
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from itertools import product

import numpy as np

from app.ai.text import content_words
from app.ai.topics import Cluster, TopicInput, cluster_papers

Embed = Callable[[Sequence[str]], np.ndarray]

MAX_GAPS = 10
MAX_QUESTIONS = 10


# --- Inputs --------------------------------------------------------------------------


@dataclass(frozen=True)
class Evidence:
    paper_id: str
    title: str
    page: int | None
    text: str


@dataclass(frozen=True)
class ClaimFact:
    winner: str
    loser: str
    evidence: Evidence


@dataclass
class PaperFacts:
    id: str
    title: str
    year: int | None
    text: str
    vector: np.ndarray | None = None
    tasks: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    # name -> the sentence showing that the paper uses it
    methods: dict[str, Evidence] = field(default_factory=dict)
    datasets: dict[str, Evidence] = field(default_factory=dict)
    metrics: dict[str, Evidence] = field(default_factory=dict)
    contributions: list[Evidence] = field(default_factory=list)
    limitations: list[Evidence] = field(default_factory=list)
    future_work: list[Evidence] = field(default_factory=list)
    claims: list[ClaimFact] = field(default_factory=list)
    references: set[str] = field(default_factory=set)


# --- Outputs -------------------------------------------------------------------------


@dataclass
class Question:
    question: str
    motivation: str
    feasibility: str
    expected_impact: str


@dataclass
class Gap:
    gap_type: str
    title: str
    description: str
    reasoning: str
    evidence: list[Evidence]
    confidence: float
    # Share of the corpus that already works on this; drives the novelty estimate.
    coverage: float
    questions: list[Question] = field(default_factory=list)
    novelty_score: float = 0.0

    @property
    def paper_ids(self) -> list[str]:
        return list(dict.fromkeys(e.paper_id for e in self.evidence))

    @property
    def novelty(self) -> str:
        if self.novelty_score >= 0.66:
            return "High"
        return "Medium" if self.novelty_score >= 0.4 else "Low"


@dataclass
class Theme:
    name: str
    evidence: list[Evidence]

    @property
    def paper_ids(self) -> list[str]:
        return list(dict.fromkeys(e.paper_id for e in self.evidence))


@dataclass
class Contradiction:
    first: str
    second: str
    first_better: list[Evidence]
    second_better: list[Evidence]


@dataclass
class CoverageRow:
    name: str
    count: int
    share: float


@dataclass
class MissingPair:
    left: str
    right: str
    kind: str  # "dataset" or "task": what ``right`` is
    expected: float  # papers expected to combine both if they were independent


@dataclass
class Trend:
    name: str
    kind: str
    direction: str  # emerging | growing | declining
    by_year: dict[int, int]


@dataclass
class Analysis:
    paper_count: int
    clusters: list[Cluster]
    coverage: dict[str, list[CoverageRow]]
    missing_pairs: list[MissingPair]
    trends: list[Trend]
    limitation_themes: list[Theme]
    future_themes: list[Theme]
    contradictions: list[Contradiction]


# --- Engine --------------------------------------------------------------------------


def analyse(papers: list[PaperFacts], embed: Embed) -> Analysis:
    coverage = {
        kind: _coverage(papers, kind) for kind in ("methods", "datasets", "metrics")
    }
    coverage["tasks"] = _count_rows([p.tasks for p in papers])
    return Analysis(
        paper_count=len(papers),
        clusters=cluster_papers(
            [TopicInput(p.id, p.text, p.vector, p.tasks + p.keywords) for p in papers]
        ),
        coverage=coverage,
        missing_pairs=_missing_pairs(papers, coverage),
        trends=_trends(papers),
        limitation_themes=mine_themes([e for p in papers for e in p.limitations], embed),
        future_themes=mine_themes([e for p in papers for e in p.future_work], embed),
        contradictions=find_contradictions([c for p in papers for c in p.claims]),
    )


def discover_gaps(papers: list[PaperFacts], analysis: Analysis, embed: Embed) -> list[Gap]:
    """Generate, score and rank gap candidates."""
    candidates = [
        *_limitation_gaps(papers, analysis),
        *_contradiction_gaps(papers, analysis),
        *_pair_gaps(papers, analysis),
        *_method_gaps(papers, analysis),
        *_future_work_gaps(papers, analysis),
    ]
    _score_novelty(candidates, papers, embed)
    candidates.sort(key=lambda g: 0.6 * g.confidence + 0.4 * g.novelty_score, reverse=True)

    # Keep the report varied: no more than three gaps of the same kind.
    kept: list[Gap] = []
    per_type: Counter[str] = Counter()
    for gap in candidates:
        if per_type[gap.gap_type] < 3 and len(kept) < MAX_GAPS:
            per_type[gap.gap_type] += 1
            kept.append(gap)
    _attach_questions(kept, papers)
    return kept


# --- Stage: coverage -----------------------------------------------------------------


def _count_rows(names_per_paper: list[list[str]]) -> list[CoverageRow]:
    total = len(names_per_paper) or 1
    counts = Counter(name for names in names_per_paper for name in set(names))
    return [CoverageRow(n, c, round(c / total, 4)) for n, c in counts.most_common()]


def _coverage(papers: list[PaperFacts], kind: str) -> list[CoverageRow]:
    return _count_rows([list(getattr(p, kind)) for p in papers])


def _missing_pairs(
    papers: list[PaperFacts], coverage: dict[str, list[CoverageRow]]
) -> list[MissingPair]:
    """Method/dataset and method/task combinations that are conspicuously absent."""
    total = len(papers)
    if total < 4:
        return []
    methods = [r for r in coverage["methods"] if r.count >= 2][:12]
    pairs = []
    for kind, rows in (("dataset", coverage["datasets"]), ("task", coverage["tasks"])):
        together = Counter(
            pair
            for p in papers
            for pair in product(p.methods, p.datasets if kind == "dataset" else p.tasks)
        )
        for method, other in product(methods, [r for r in rows if r.count >= 2][:12]):
            if method.name != other.name and not together[(method.name, other.name)]:
                expected = total * method.share * other.share
                pairs.append(MissingPair(method.name, other.name, kind, expected))
    pairs.sort(key=lambda p: p.expected, reverse=True)
    return pairs[:20]


# --- Stage: trends -------------------------------------------------------------------


def _trends(papers: list[PaperFacts]) -> list[Trend]:
    dated = [p for p in papers if p.year]
    years = sorted(p.year for p in dated)
    if len(dated) < 4 or years[0] == years[-1]:
        return []
    pivot = years[len(years) // 2]
    if pivot == years[0]:
        pivot = next(y for y in years if y > years[0])
    early = [p for p in dated if p.year < pivot]
    recent = [p for p in dated if p.year >= pivot]

    trends = []
    for kind in ("methods", "datasets", "tasks"):
        names = {name for p in dated for name in getattr(p, kind)}
        for name in names:
            before = sum(name in getattr(p, kind) for p in early)
            after = sum(name in getattr(p, kind) for p in recent)
            if before + after < 2:
                continue
            change = after / len(recent) - before / len(early)
            if before == 0:
                direction = "emerging"
            elif change >= 0.15:
                direction = "growing"
            elif change <= -0.15:
                direction = "declining"
            else:
                continue
            by_year = Counter(p.year for p in dated if name in getattr(p, kind))
            trends.append(
                (abs(change), Trend(name, kind, direction, dict(sorted(by_year.items()))))
            )
    trends.sort(key=lambda t: (-t[0], t[1].name))
    return [trend for _, trend in trends[:15]]


# --- Stage: limitation mining --------------------------------------------------------

_THEMES: dict[str, str] = {
    "High computational cost": r"comput\w* (?:cost|expens|intens|complex|overhead|demand|"
    r"burden|resource|prohib)|(?:cost|expens)\w* (?:to |of )?(?:comput|train)|"
    r"training time|\bGPUs?\b|quadratic|FLOPs",
    "High energy consumption": r"\benergy\b|\bpower consumption\b|\bbattery\b|carbon",
    "Memory requirements": r"\bmemory\b|\bstorage (?:cost|requirement|footprint)",
    "Dependence on large or labelled datasets": r"label(?:l)?ed (?:data|examples|samples)|"
    r"annotat|(?:large|massive|more|limited|scarce|insufficient|small)[\w ]{0,20}"
    r"(?:data\b|datasets?|samples)|data (?:scarcity|hungry|availability)",
    "Limited generalisation": r"generali[sz]|unseen|out-of-d|other (?:domains|tasks|"
    r"languages|datasets)|domain shift|transfer(?:ab|s? poorly)",
    "Communication overhead": r"communicat\w* (?:cost|overhead|rounds|efficien|bottleneck)|"
    r"bandwidth",
    "Latency and real-time constraints": r"latency|real[- ]time|inference (?:time|speed)|"
    r"\bslow(?:er)?\b",
    "Scalability": r"scalab|\bscale (?:to|up|well|poorly)|"
    r"large[- ]scale (?:deploy|setting)",
    "Interpretability": r"interpretab|explainab|black[- ]box|transparen",
    "Privacy and security": r"priva(?:cy|te)|\bsecur|adversar|poison|leak",
    "Robustness to noise and shift": r"robust|nois[ey]|heterogene|non[- ]IID|imbalanc",
    "Bias and fairness": r"\bbias(?:ed|es)?\b|fairness|ethic",
    "Long-sequence handling": r"long(?:er)?[- ](?:sequence|document|input|context|range)",
    "Hallucination and factual errors": r"hallucinat|factual|incorrect answers?",
    "Narrow evaluation": r"only (?:evaluat|test|consider|on )|"
    r"simulat\w+ (?:only|environment|data)|single dataset|"
    r"real[- ]world (?:deploy|setting|evaluat|validat|test)",
}
_THEME_PATTERNS = {name: re.compile(rx, re.I) for name, rx in _THEMES.items()}


def mine_themes(statements: list[Evidence], embed: Embed) -> list[Theme]:
    """Group statements that describe the same issue, most widespread first."""
    grouped: dict[str, list[Evidence]] = defaultdict(list)
    unmatched: list[Evidence] = []
    for statement in statements:
        names = [n for n, rx in _THEME_PATTERNS.items() if rx.search(statement.text)]
        for name in names[:2]:
            grouped[name].append(statement)
        if not names:
            unmatched.append(statement)
    themes = [Theme(name, evidence) for name, evidence in grouped.items()]
    themes.extend(_similar_statements(unmatched, embed))
    themes.sort(key=lambda t: (-len(t.paper_ids), -len(t.evidence), t.name))
    return themes


def _similar_statements(
    statements: list[Evidence], embed: Embed, threshold: float = 0.8
) -> list[Theme]:
    """Issues outside the known themes count when several papers voice them alike."""
    if len(statements) < 2:
        return []
    vectors = np.asarray(embed([s.text for s in statements]))
    similarity = vectors @ vectors.T
    themes, used = [], set()
    for i in range(len(statements)):
        if i in used:
            continue
        members = [
            j
            for j in range(len(statements))
            if j not in used and similarity[i, j] >= threshold
        ]
        evidence = [statements[j] for j in members]
        if len({e.paper_id for e in evidence}) >= 2 and (name := _shared_topic(evidence)):
            used.update(members)
            themes.append(Theme(name, evidence))
    return themes


# Words of sentences such as "We plan to investigate this approach further in future
# work", which are alike in every paper and say nothing about its subject.
_GENERIC = frozenset(
    re.findall(
        r"\w+",
        """plan plans planned investigate investigating investigation investigations explore
        exploring exploration study studying studies examine future further direction
        directions research researchers leave left remain remains open question questions
        interesting promising improve improving improvement improvements extend extending
        extension extensions apply applying application applications consider hope believe
        expect important possible potential potentially additional better next step steps
        result results performance experiment experiments technique techniques limitation
        limitations limited problem problems issue issues challenge challenges paper
        various several many different need needs needed require requires required use
        used using however still currently current main show shows due whether""",
    )
)


def _shared_topic(evidence: list[Evidence]) -> str | None:
    """A name made of the subject words that more than one paper uses, if there are any."""
    papers_by_word: dict[str, set[str]] = defaultdict(set)
    for statement in evidence:
        for word in content_words(statement.text) - _GENERIC:
            papers_by_word[word].add(statement.paper_id)
    shared = {word for word, papers in papers_by_word.items() if len(papers) >= 2}
    in_order = dict.fromkeys(
        word
        for statement in evidence
        for word in re.findall(r"[a-z][a-z0-9-]{2,}", statement.text.lower())
        if word in shared
    )
    name = " ".join(list(in_order)[:4])
    return name[:1].upper() + name[1:] or None


# --- Stage: contradictions -----------------------------------------------------------


def find_contradictions(claims: list[ClaimFact]) -> list[Contradiction]:
    """Pairs of methods that different papers rank in opposite order."""
    by_order: dict[tuple[str, str], list[Evidence]] = defaultdict(list)
    for claim in claims:
        by_order[(claim.winner, claim.loser)].append(claim.evidence)
    found = []
    for (a, b), forward in by_order.items():
        backward = by_order.get((b, a), []) if a < b else []
        forward_papers = {e.paper_id for e in forward}
        backward_papers = {e.paper_id for e in backward}
        if backward_papers - forward_papers and forward_papers - backward_papers:
            found.append(Contradiction(a, b, forward, backward))
    found.sort(key=lambda c: -(len(c.first_better) + len(c.second_better)))
    return found


# --- Stage: gap candidates -----------------------------------------------------------


def _support_confidence(supporting: int, total: int) -> float:
    """Grows with independent papers, and is held back while the library is small."""
    support = 1 - math.exp(-supporting / 2.5)
    corpus = min(1.0, 0.6 + total / 25)
    return round(support * corpus, 3)


def _absence_confidence(expected: float, total: int) -> float:
    """Chance that an absence is real and not just the result of a small sample.

    If two things occur independently, they meet in ``expected`` papers on average, so
    seeing none by accident has probability exp(-expected).
    """
    return round((1 - math.exp(-expected)) * (1 - math.exp(-total / 12)), 3)


def _topic_of(paper_ids: Sequence[str], clusters: list[Cluster]) -> str | None:
    ids = set(paper_ids)
    ranked = sorted(clusters, key=lambda c: -len(ids & set(c.paper_ids)))
    if ranked and len(clusters) > 1:
        overlap = len(ids & set(ranked[0].paper_ids))
        if overlap >= len(ids) * 0.6:
            return ranked[0].label
    return None


def _papers(count: int) -> str:
    return f"{count} paper" if count == 1 else f"{count} papers"


def _limitation_gaps(papers: list[PaperFacts], analysis: Analysis) -> list[Gap]:
    total = len(papers)
    gaps = []
    for theme in analysis.limitation_themes:
        support = len(theme.paper_ids)
        if support < (2 if total >= 4 else 1):
            continue
        topic = _topic_of(theme.paper_ids, analysis.clusters)
        pattern = _THEME_PATTERNS.get(theme.name)
        tackling = [
            p.id
            for p in papers
            if pattern and any(pattern.search(c.text) for c in p.contributions)
        ]
        where = f" in {topic}" if topic else ""
        gaps.append(
            Gap(
                gap_type="recurring_limitation",
                title=f"{theme.name}: an unresolved limitation{where}",
                description=(
                    f"Based on the indexed literature, {_papers(support)} out of {total} "
                    f"report {_lower_first(theme.name)} as a limitation, while "
                    f"{_papers(len(tackling)) if tackling else 'no paper'} "
                    f"{'presents' if len(tackling) < 2 else 'present'} a contribution "
                    "aimed at it."
                ),
                reasoning=(
                    "The same weakness is acknowledged independently by several groups. "
                    "A limitation that keeps being reported but is rarely addressed is "
                    "evidence of an open problem."
                ),
                evidence=_spread(theme.evidence),
                confidence=_support_confidence(support, total),
                coverage=len(tackling) / total,
            )
        )
    return gaps


def _contradiction_gaps(papers: list[PaperFacts], analysis: Analysis) -> list[Gap]:
    total = len(papers)
    gaps = []
    for item in analysis.contradictions:
        evidence = _spread(item.first_better, 3) + _spread(item.second_better, 3)
        ids = {e.paper_id for e in evidence}
        compared = sum(item.first in p.methods and item.second in p.methods for p in papers)
        gaps.append(
            Gap(
                gap_type="contradiction",
                title=f"Conflicting findings on {item.first} versus {item.second}",
                description=(
                    f"Based on the indexed literature, {_papers(len(item.first_better))} "
                    f"favour {item.first} over {item.second}, and "
                    f"{_papers(len(item.second_better))} report the opposite."
                ),
                reasoning=(
                    "The papers may differ in data, scale or tuning. This is a possible "
                    "contradiction that a controlled comparison could settle, not proof "
                    "that either result is wrong."
                ),
                evidence=evidence,
                confidence=_support_confidence(len(ids), total),
                coverage=compared / total,
            )
        )
    return gaps


def _pair_gaps(papers: list[PaperFacts], analysis: Analysis) -> list[Gap]:
    total = len(papers)
    gaps = []
    for pair in analysis.missing_pairs[:6]:
        confidence = _absence_confidence(pair.expected, total)
        if confidence < 0.15:
            continue
        other = "datasets" if pair.kind == "dataset" else "tasks"
        with_method = [p for p in papers if pair.left in p.methods]
        with_other = [p for p in papers if pair.right in getattr(p, other)]
        verb = "evaluates" if pair.kind == "dataset" else "applies"
        link = "on" if pair.kind == "dataset" else "to"
        studied = "on" if pair.kind == "dataset" else "for"
        evidence = [p.methods[pair.left] for p in with_method][:3]
        if pair.kind == "dataset":
            evidence += [p.datasets[pair.right] for p in with_other][:3]
        else:
            evidence += [e for p in with_other[:3] for e in _task_evidence(p, pair.right)]
        gaps.append(
            Gap(
                gap_type="missing_combination",
                title=f"{pair.left} has not been studied {studied} {pair.right}",
                description=(
                    f"Based on the indexed literature, {pair.left} appears in "
                    f"{_papers(len(with_method))} and {pair.right} in "
                    f"{_papers(len(with_other))}, yet no indexed paper {verb} "
                    f"{pair.left} {link} {pair.right}."
                ),
                reasoning=(
                    f"With this frequency, about {pair.expected:.1f} of {total} papers "
                    "would be expected to combine the two. The absence may reflect a real "
                    "gap, or work that is not in this library yet."
                ),
                evidence=evidence,
                confidence=confidence,
                coverage=0.0,
            )
        )
    return gaps


def _task_evidence(paper: PaperFacts, task: str) -> list[Evidence]:
    pattern = re.compile(re.escape(task), re.I)
    pool = [*paper.contributions, *paper.methods.values(), *paper.limitations]
    return [e for e in pool if pattern.search(e.text)][:1]


def _method_gaps(papers: list[PaperFacts], analysis: Analysis) -> list[Gap]:
    """Methods that barely appear next to one that dominates the corpus."""
    total = len(papers)
    rows = analysis.coverage["methods"]
    if total < 5 or not rows or rows[0].share < 0.4:
        return []
    dominant = rows[0]
    emerging = {t.name for t in analysis.trends if t.direction == "emerging"}
    rare = [r for r in rows if r.count <= max(1, total * 0.1)]

    def recency(row: CoverageRow) -> tuple[bool, int]:
        return row.name in emerging, max(
            (p.year or 0 for p in papers if row.name in p.methods), default=0
        )

    gaps = []
    for row in sorted(rare, key=recency, reverse=True)[:3]:
        users = [p for p in papers if row.name in p.methods]
        contrast = [p for p in papers if dominant.name in p.methods and p not in users]
        gaps.append(
            Gap(
                gap_type="underexplored_method",
                title=f"{row.name} remains relatively unexplored",
                description=(
                    f"Based on the indexed literature, {dominant.name} is used in "
                    f"{dominant.share:.0%} of the {total} papers, while {row.name} "
                    f"appears in only {_papers(row.count)} ({row.share:.0%})."
                ),
                reasoning=(
                    "Attention is concentrated on one family of methods. Comparing the "
                    "rarely used alternative under the same conditions would show whether "
                    "the concentration is justified."
                ),
                evidence=[p.methods[row.name] for p in users][:3]
                + [p.methods[dominant.name] for p in contrast][:3],
                confidence=round(
                    _absence_confidence(total * dominant.share * 0.5, total) * 0.8, 3
                ),
                coverage=row.share,
            )
        )
    return gaps


def _future_work_gaps(papers: list[PaperFacts], analysis: Analysis) -> list[Gap]:
    total = len(papers)
    already = {t.name for t in analysis.limitation_themes if len(t.paper_ids) >= 2}
    gaps = []
    for theme in analysis.future_themes:
        support = len(theme.paper_ids)
        if theme.name in already or support < (2 if total >= 4 else 1):
            continue
        topic = _topic_of(theme.paper_ids, analysis.clusters)
        where = f" in {topic}" if topic else ""
        gaps.append(
            Gap(
                gap_type="requested_by_authors",
                title=f"{theme.name}: future work called for{where}",
                description=(
                    f"Based on the indexed literature, the authors of {_papers(support)} "
                    f"out of {total} name work on {_lower_first(theme.name)} as a "
                    "next step."
                ),
                reasoning=(
                    "Authors know best where their own study stopped. Independent papers "
                    "pointing the same way suggest the step has not been taken yet."
                ),
                evidence=_spread(theme.evidence),
                confidence=_support_confidence(support, total),
                coverage=0.1,
            )
        )
    return gaps


def _spread(evidence: list[Evidence], limit: int = 6) -> list[Evidence]:
    """Up to ``limit`` items, taking one from each paper before repeating a paper."""
    by_paper: dict[str, list[Evidence]] = defaultdict(list)
    for item in evidence:
        by_paper[item.paper_id].append(item)
    picked: list[Evidence] = []
    queues = list(by_paper.values())
    while queues and len(picked) < limit:
        for queue in queues:
            if len(picked) < limit:
                picked.append(queue.pop(0))
        queues = [q for q in queues if q]
    return picked


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


# --- Stage: novelty ------------------------------------------------------------------


def _score_novelty(gaps: list[Gap], papers: list[PaperFacts], embed: Embed) -> None:
    """Estimate novelty relative to the library, between 0 and 1.

    Combines how much of the corpus already covers the topic, how similar the closest
    papers are, and how much the supporting papers cite the same work (a sign of a
    mature topic).
    """
    if not gaps:
        return
    vectors = [p.vector for p in papers if p.vector is not None]
    closeness = [0.5] * len(gaps)
    if vectors:
        described = np.asarray(embed([f"{g.title}. {g.description}" for g in gaps]))
        similarity = described @ np.vstack(vectors).T
        nearest = np.sort(similarity, axis=1)[:, -3:].mean(axis=1)
        # Sentence embeddings rarely fall below 0.3 or exceed 0.9 for related text.
        closeness = np.clip((nearest - 0.3) / 0.6, 0, 1).tolist()

    references = {p.id: p.references for p in papers}
    for gap, close in zip(gaps, closeness, strict=True):
        overlap = _citation_overlap([references[i] for i in gap.paper_ids])
        score = (
            0.5 * (1 - min(1.0, gap.coverage * 2)) + 0.3 * (1 - close) + 0.2 * (1 - overlap)
        )
        gap.novelty_score = round(float(score), 3)


def _citation_overlap(reference_sets: list[set[str]]) -> float:
    sets = [s for s in reference_sets if s]
    if len(sets) < 2:
        return 0.0
    shared = Counter(key for s in sets for key in s)
    return sum(count > 1 for count in shared.values()) / len(shared)


# --- Stage: research questions -------------------------------------------------------


def _attach_questions(gaps: list[Gap], papers: list[PaperFacts]) -> None:
    by_id = {p.id: p for p in papers}
    remaining = MAX_QUESTIONS
    # One question per gap first; a second for the strongest gaps while room is left.
    drafts = [_draft_questions(gap, [by_id[i] for i in gap.paper_ids]) for gap in gaps]
    for round_index in (0, 1):
        for gap, questions in zip(gaps, drafts, strict=True):
            if remaining and round_index < len(questions):
                gap.questions.append(questions[round_index])
                remaining -= 1


def _draft_questions(gap: Gap, support: list[PaperFacts]) -> list[Question]:
    datasets = Counter(d for p in support for d in p.datasets)
    tasks = Counter(t for p in support for t in p.tasks)
    common = [name for name, _ in datasets.most_common(3)]
    setting = tasks.most_common(1)[0][0].lower() if tasks else "the studied setting"
    feasibility = (
        f"Data already used in this corpus ({', '.join(common)}) can serve as a "
        "starting point, and the supporting papers provide baselines."
        if common
        else "The supporting papers provide baselines; suitable evaluation data must "
        "still be identified."
    )

    def ask(question: str, impact: str) -> Question:
        return Question(question, gap.description, feasibility, impact)

    if gap.gap_type == "recurring_limitation":
        issue = _lower_first(gap.title.split(":")[0])
        return [
            ask(
                f"How can {issue} be reduced in {setting} without losing the quality "
                "reported by current approaches?",
                f"Removes a weakness that {_papers(len(support))} in this library share.",
            ),
            ask(
                f"Which design choices contribute most to {issue} in {setting}?",
                "Shows where optimisation effort pays off before a new method is built.",
            ),
        ]
    if gap.gap_type == "contradiction":
        pair = gap.title.removeprefix("Conflicting findings on ")
        return [
            ask(
                f"Under which conditions (data size, compute budget, tuning) does the "
                f"ranking of {pair} change?",
                "Replaces conflicting reports with guidance on when to use which method.",
            )
        ]
    if gap.gap_type == "missing_combination":
        method, other = re.split(
            r" has not been studied (?:on|for) ", gap.title, maxsplit=1
        )
        return [
            ask(
                f"How does {method} perform on {other}, compared with the methods already "
                "reported there?",
                "Fills an empty cell in the comparison tables of this literature.",
            )
        ]
    if gap.gap_type == "underexplored_method":
        method = gap.title.removesuffix(" remains relatively unexplored")
        return [
            ask(
                f"Can {method} match or exceed the dominant approach in {setting} under "
                "equal compute and data budgets?",
                "Tests whether the field's focus on one family of methods is warranted.",
            )
        ]
    issue = _lower_first(gap.title.split(":")[0])
    return [
        ask(
            f"What would a first study of {issue} in {setting} need to show to answer "
            "the open points raised by these authors?",
            "Takes up a step that several author teams consider necessary.",
        )
    ]
