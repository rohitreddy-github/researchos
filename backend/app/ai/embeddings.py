"""Embedding and re-ranking models, loaded once per process on first use."""

import threading
from collections.abc import Sequence
from typing import Any, Protocol

import numpy as np

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_KNOWN_DIMENSIONS = {
    "BAAI/bge-large-en-v1.5": 1024,
    "BAAI/bge-base-en-v1.5": 768,
    "BAAI/bge-small-en-v1.5": 384,
    "sentence-transformers/all-MiniLM-L6-v2": 384,
}
# BGE models are trained with an instruction in front of queries, but not passages.
_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Embedder(Protocol):
    name: str

    @property
    def dimension(self) -> int: ...

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


class Reranker(Protocol):
    def score(self, query: str, passages: Sequence[str]) -> list[float]: ...


def _open_model(model_class: type, name: str, **options: Any) -> Any:
    """Use the downloaded copy without going online, and download only what is missing."""
    try:
        return model_class(name, device="cpu", local_files_only=True, **options)
    except (OSError, ValueError):
        logger.info("Downloading model", extra={"model": name})
        return model_class(name, device="cpu", **options)


class SentenceTransformerEmbedder:
    def __init__(self, name: str) -> None:
        self.name = name
        self._model = None
        self._lock = threading.Lock()

    def _load(self):
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model", extra={"model": self.name})
                self._model = _open_model(SentenceTransformer, self.name)
        return self._model

    @property
    def dimension(self) -> int:
        if settings.EMBEDDING_DIM:
            return settings.EMBEDDING_DIM
        if self.name in _KNOWN_DIMENSIONS:
            return _KNOWN_DIMENSIONS[self.name]
        return int(self._load().encode(["dimension probe"]).shape[1])

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        return self._load().encode(
            list(texts),
            batch_size=settings.EMBEDDING_BATCH_SIZE,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

    def embed_query(self, text: str) -> np.ndarray:
        prefix = _BGE_QUERY_PREFIX if "bge-" in self.name.lower() else ""
        return self._load().encode(
            prefix + text, normalize_embeddings=True, show_progress_bar=False
        )


class CrossEncoderReranker:
    def __init__(self, name: str) -> None:
        self.name = name
        self._model = None
        self._lock = threading.Lock()

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        """Relevance of each passage to the query, between 0 and 1."""
        if not passages:
            return []
        with self._lock:
            if self._model is None:
                from sentence_transformers import CrossEncoder

                logger.info("Loading re-ranking model", extra={"model": self.name})
                self._model = _open_model(CrossEncoder, self.name, max_length=512)
        logits = np.asarray(
            self._model.predict(
                [(query, p) for p in passages],
                show_progress_bar=False,
                activation_fn=_identity(),
            )
        )
        return (1 / (1 + np.exp(-logits))).astype(float).tolist()


def _identity():
    import torch

    return torch.nn.Identity()


_embedder: Embedder | None = None
_reranker: Reranker | None = None


def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformerEmbedder(settings.EMBEDDING_MODEL)
    return _embedder


def get_reranker() -> Reranker | None:
    global _reranker
    if _reranker is None and settings.RERANKER_ENABLED:
        _reranker = CrossEncoderReranker(settings.RERANKER_MODEL)
    return _reranker


def set_models(embedder: Embedder | None, reranker: Reranker | None) -> None:
    """Replace the models (used by tests)."""
    global _embedder, _reranker
    _embedder, _reranker = embedder, reranker


def load_models() -> None:
    """Load both models now, downloading them first if necessary."""
    get_embedder().embed_query("warm up")
    reranker = get_reranker()
    if reranker is not None:
        reranker.score("warm up", ["warm up"])
