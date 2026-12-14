"""Qdrant access.

Two collections are kept: one point per document chunk, keyed by the chunk's PostgreSQL
id, and one point per paper (the mean of its chunks) for comparing whole papers.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchAny,
    MatchValue,
    PayloadSchemaType,
    PointIdsList,
    PointStruct,
    VectorParams,
)

from app.core.config import settings


@dataclass(frozen=True)
class VectorPoint:
    chunk_id: str
    vector: list[float]
    page: int | None
    chunk_index: int


@dataclass(frozen=True)
class VectorHit:
    chunk_id: str
    paper_id: str
    score: float


class VectorStore:
    def __init__(self, client: QdrantClient, collection: str) -> None:
        self._client = client
        self._collection = collection
        self._papers = f"{collection}_papers"
        self._ready = False

    def ensure_collection(self, dimension: int) -> None:
        if self._ready:
            return
        if self._client.collection_exists(self._collection):
            info = self._client.get_collection(self._collection)
            actual = info.config.params.vectors.size
            if actual != dimension:
                raise RuntimeError(
                    f"Qdrant collection '{self._collection}' stores {actual}-dimension "
                    f"vectors but EMBEDDING_MODEL={settings.EMBEDDING_MODEL} produces "
                    f"{dimension}. Set QDRANT_COLLECTION to a new name and run "
                    "`python -m app.cli reprocess-all` to re-index your papers."
                )
        else:
            self._create(self._collection, dimension)
            self._client.create_payload_index(
                self._collection, "paper_id", PayloadSchemaType.KEYWORD
            )
        if not self._client.collection_exists(self._papers):
            self._create(self._papers, dimension)
        self._ready = True

    def _create(self, name: str, dimension: int) -> None:
        self._client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )

    def replace_paper(
        self, paper_id: str, points: Sequence[VectorPoint], batch_size: int = 128
    ) -> None:
        """Swap everything stored for a paper for these chunks."""
        self.ensure_collection(len(points[0].vector))
        self.delete_paper(paper_id)
        for start in range(0, len(points), batch_size):
            self._client.upsert(
                collection_name=self._collection,
                wait=True,
                points=[
                    PointStruct(
                        id=p.chunk_id,
                        vector=p.vector,
                        payload={
                            "paper_id": paper_id,
                            "page": p.page,
                            "chunk_index": p.chunk_index,
                        },
                    )
                    for p in points[start : start + batch_size]
                ],
            )
        mean = np.mean([p.vector for p in points], axis=0)
        if np.linalg.norm(mean) > 0:
            self._client.upsert(
                collection_name=self._papers,
                wait=True,
                points=[PointStruct(id=paper_id, vector=mean.tolist(), payload={})],
            )

    def search(
        self, vector: list[float], paper_ids: Sequence[str], limit: int
    ) -> list[VectorHit]:
        if not paper_ids:
            return []
        response = self._client.query_points(
            collection_name=self._collection,
            query=vector,
            query_filter=Filter(
                must=[FieldCondition(key="paper_id", match=MatchAny(any=list(paper_ids)))]
            ),
            limit=limit,
        )
        return [
            VectorHit(str(p.id), str(p.payload["paper_id"]), float(p.score))
            for p in response.points
        ]

    def paper_vectors(self, paper_ids: Sequence[str]) -> dict[str, np.ndarray]:
        """The L2-normalised mean vector of each paper that has been indexed."""
        if not paper_ids or not self._client.collection_exists(self._papers):
            return {}
        result = {}
        for start in range(0, len(paper_ids), 256):
            records = self._client.retrieve(
                collection_name=self._papers,
                ids=list(paper_ids[start : start + 256]),
                with_vectors=True,
            )
            for record in records:
                vector = np.asarray(record.vector, dtype=float)
                result[str(record.id)] = vector / np.linalg.norm(vector)
        return result

    def delete_paper(self, paper_id: str) -> None:
        if self._client.collection_exists(self._collection):
            chunks = Filter(
                must=[FieldCondition(key="paper_id", match=MatchValue(value=paper_id))]
            )
            self._client.delete(
                collection_name=self._collection,
                points_selector=FilterSelector(filter=chunks),
                wait=True,
            )
        if self._client.collection_exists(self._papers):
            self._client.delete(
                collection_name=self._papers,
                points_selector=PointIdsList(points=[paper_id]),
                wait=True,
            )

    def ping(self) -> None:
        self._client.get_collections()


@lru_cache
def get_vector_store() -> VectorStore:
    client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT, timeout=30)
    return VectorStore(client, settings.QDRANT_COLLECTION)
