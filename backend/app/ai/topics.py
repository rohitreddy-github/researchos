"""Topic clustering: k-means on paper embeddings, labelled with class-based TF-IDF.

This is the same recipe BERTopic uses (embed, cluster, c-TF-IDF) without its
UMAP/HDBSCAN stage, which needs far more documents than a personal library holds.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import (
    ENGLISH_STOP_WORDS,
    CountVectorizer,
    TfidfVectorizer,
)
from sklearn.metrics import silhouette_score

from app.ai.text import STOPWORDS

_STOPWORDS = sorted(ENGLISH_STOP_WORDS | STOPWORDS | {"et", "al", "fig", "table"})
_TOKEN = r"(?u)\b[a-zA-Z][a-zA-Z0-9-]{2,}\b"
_MIN_PAPERS_TO_SPLIT = 4
_MAX_CLUSTERS = 8
_MIN_SILHOUETTE = 0.04


@dataclass
class TopicInput:
    paper_id: str
    text: str
    vector: np.ndarray | None
    tags: list[str]  # tasks and keywords, used as human-readable label candidates


@dataclass
class Cluster:
    label: str
    keywords: list[str]
    paper_ids: list[str]


def cluster_papers(papers: Sequence[TopicInput]) -> list[Cluster]:
    """Group papers by topic. Clusters are ordered from largest to smallest."""
    if not papers:
        return []
    labels = _assign(papers)
    groups: dict[int, list[TopicInput]] = {}
    for label, paper in zip(labels, papers, strict=True):
        groups.setdefault(int(label), []).append(paper)
    ordered = sorted(groups.values(), key=len, reverse=True)
    terms = _class_tfidf([" ".join(p.text for p in group) for group in ordered])

    clusters, used = [], set()
    for group, keywords in zip(ordered, terms, strict=True):
        label = _label(group, keywords, used)
        used.add(label)
        clusters.append(Cluster(label, keywords, [p.paper_id for p in group]))
    return clusters


def _assign(papers: Sequence[TopicInput]) -> np.ndarray:
    count = len(papers)
    if count < _MIN_PAPERS_TO_SPLIT:
        return np.zeros(count, dtype=int)
    if all(p.vector is not None for p in papers):
        matrix = np.vstack([p.vector for p in papers])
    else:
        try:
            matrix = (
                TfidfVectorizer(stop_words=_STOPWORDS, token_pattern=_TOKEN)
                .fit_transform(p.text for p in papers)
                .toarray()
            )
        except ValueError:  # no usable words at all
            return np.zeros(count, dtype=int)

    best_labels, best_score = np.zeros(count, dtype=int), _MIN_SILHOUETTE
    for k in range(2, min(_MAX_CLUSTERS, count // 2) + 1):
        labels = KMeans(n_clusters=k, n_init=10, random_state=0).fit_predict(matrix)
        if len(set(labels)) < 2:
            continue
        score = silhouette_score(matrix, labels, metric="cosine")
        if score > best_score:
            best_labels, best_score = labels, score
    return best_labels


def _class_tfidf(documents: list[str], top: int = 8) -> list[list[str]]:
    """The most characteristic terms of each document relative to the others."""
    try:
        vectorizer = CountVectorizer(
            stop_words=_STOPWORDS, token_pattern=_TOKEN, ngram_range=(1, 2)
        )
        counts = vectorizer.fit_transform(documents).toarray().astype(float)
    except ValueError:
        return [[] for _ in documents]
    names = vectorizer.get_feature_names_out()
    frequency = counts / np.maximum(counts.sum(axis=1, keepdims=True), 1)
    average = counts.sum() / len(documents)
    weights = frequency * np.log(1 + average / np.maximum(counts.sum(axis=0), 1))

    result = []
    for row in weights:
        picked: list[str] = []
        for index in np.argsort(row)[::-1]:
            if row[index] <= 0 or len(picked) == top:
                break
            term = names[index]
            # Skip "learning" once "federated learning" is in the list, and vice versa.
            if any(term in p or p in term for p in picked):
                continue
            picked.append(term)
        result.append(picked)
    return result


def _label(group: list[TopicInput], keywords: list[str], used: set[str]) -> str:
    tags = Counter(tag for paper in group for tag in set(paper.tags))
    for tag, count in tags.most_common(5):
        if count >= max(2, len(group) * 0.4) and tag not in used:
            return tag
    if len(group) == 1 and group[0].tags and group[0].tags[0] not in used:
        return group[0].tags[0]
    for size in (1, 2, 3):
        label = " / ".join(term.title() for term in keywords[:size])
        if label and label not in used:
            return label
    return f"Topic {len(used) + 1}"
