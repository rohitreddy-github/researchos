"""Test setup: real PostgreSQL, everything else replaced by fast in-process versions."""

import os

# Must be set before the application reads its settings. LLM_PROVIDER=none makes sure the
# tests can never call a paid API, whatever is in the developer's .env file.
os.environ.update(
    ENVIRONMENT="testing",
    LLM_PROVIDER="none",
    GOOGLE_API_KEY="",
    OPENAI_API_KEY="",
    ANTHROPIC_API_KEY="",
    GOOGLE_CLIENT_ID="",
    CACHE_ENABLED="false",
    RATE_LIMIT_ENABLED="false",
    REDIS_URL="redis://127.0.0.1:1/0",
    QDRANT_COLLECTION="test_chunks",
    SECRET_KEY="test-secret-key-that-is-long-enough-for-hs256",
)

import hashlib
import io
from collections.abc import Iterator

import numpy as np
import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy import text

from app.ai import embeddings, llm
from app.ai.text import content_words
from app.core import storage, vector_db
from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app
from app.worker import tasks  # noqa: F401  (registers the tasks)
from tests.factories import PAPERS, make_pdf

if "test" not in (engine.url.database or ""):
    pytest.exit("Refusing to run: the database name must contain 'test'", returncode=3)

celery_app.conf.update(task_always_eager=True, task_eager_propagates=False)


class HashingEmbedder:
    """Deterministic bag-of-words vectors: texts that share words are similar."""

    name = "test-embedder"
    dimension = 256

    def _embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimension)
        for word in content_words(text):
            digest = hashlib.md5(word[:6].encode()).digest()
            vector[int.from_bytes(digest[:4]) % self.dimension] += 1
        if not vector.any():
            vector[0] = 1
        return vector / np.linalg.norm(vector)

    def embed_documents(self, texts) -> np.ndarray:
        return np.vstack([self._embed(t) for t in texts])

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed(text)


class MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def put(self, name, data, size, content_type) -> None:
        self.objects[name] = data.read()

    def stream(self, name, chunk_size=65536) -> Iterator[bytes]:
        yield self.objects[name]

    def exists(self, name) -> bool:
        return name in self.objects

    def delete(self, name) -> None:
        self.objects.pop(name, None)

    def ping(self) -> None:
        pass


class FakeProvider(llm.LLMProvider):
    """Returns prepared answers. An exception in the list is raised instead."""

    name = "fake"
    model = "fake-1"

    def __init__(self) -> None:
        self.answers: list[str | Exception] = []
        self.prompts: list[tuple[str, str]] = []

    def _next(self, system: str, prompt: str) -> str:
        self.prompts.append((system, prompt))
        answer = self.answers.pop(0) if self.answers else llm.LLMError("nothing prepared")
        if isinstance(answer, Exception):
            raise answer
        return answer

    def complete(self, system: str, prompt: str, *, json_mode: bool) -> str:
        return self._next(system, prompt)

    def stream(self, system: str, prompt: str) -> Iterator[str]:
        answer = self._next(system, prompt)
        for start in range(0, len(answer), 12):
            yield answer[start : start + 12]


@pytest.fixture(scope="session", autouse=True)
def _schema() -> Iterator[None]:
    Base.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _isolate(monkeypatch) -> Iterator[None]:
    """A clean database, object store, vector store and set of models for every test."""
    names = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {names} CASCADE"))

    vector_db.get_vector_store.cache_clear()
    store = vector_db.VectorStore(QdrantClient(":memory:"), settings.QDRANT_COLLECTION)
    memory = MemoryStorage()
    _override(monkeypatch, "get_vector_store", lambda: store)
    _override(monkeypatch, "get_storage", lambda: memory)
    embeddings.set_models(HashingEmbedder(), None)
    monkeypatch.setattr(settings, "RERANKER_ENABLED", False)
    llm.set_llm(None)
    yield


def _override(monkeypatch, name: str, replacement) -> None:
    """Replace a factory in every module that imported it."""
    import sys

    for module in list(sys.modules.values()):
        if getattr(module, "__name__", "").startswith("app.") and hasattr(module, name):
            monkeypatch.setattr(module, name, replacement)


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def object_storage() -> MemoryStorage:
    return storage.get_storage()


@pytest.fixture
def fake_llm() -> FakeProvider:
    provider = FakeProvider()
    llm.set_llm(llm.LLM(provider))
    return provider


class ApiClient:
    """A signed-in user."""

    def __init__(self, email: str) -> None:
        self.http = TestClient(app, raise_server_exceptions=False)
        self.email, self.password = email, "correct horse battery"
        response = self.http.post(
            "/api/v1/auth/register",
            json={"email": email, "password": self.password, "full_name": "Test User"},
        )
        assert response.status_code == 201, response.text
        self.id = response.json()["id"]
        self.login()

    def login(self) -> None:
        response = self.http.post(
            "/api/v1/auth/login", data={"username": self.email, "password": self.password}
        )
        assert response.status_code == 200, response.text
        self.tokens = response.json()
        self.http.headers["Authorization"] = f"Bearer {self.tokens['access_token']}"

    def request(self, method: str, path: str, expect: int | None = None, **kwargs):
        response = self.http.request(method, f"/api/v1{path}", **kwargs)
        if expect is not None:
            assert response.status_code == expect, response.text
        return response

    def get(self, path: str, expect: int = 200, **params):
        return self.request("GET", path, expect, params=params).json()

    def post(self, path: str, body: dict | None = None, expect: int = 200):
        return self.request("POST", path, expect, json=body or {}).json()

    def upload(self, pdf: bytes, name: str = "paper.pdf", expect: int = 201, **data):
        files = {"file": (name, io.BytesIO(pdf), "application/pdf")}
        return self.request("POST", "/papers", expect, files=files, data=data).json()


@pytest.fixture
def client() -> ApiClient:
    return ApiClient("ada@example.com")


@pytest.fixture
def other_client() -> ApiClient:
    return ApiClient("grace@example.com")


@pytest.fixture
def library(client: ApiClient) -> dict[str, dict]:
    """Six processed papers with overlapping methods, datasets and limitations."""
    papers = {
        key: client.upload(make_pdf(spec), f"{key}.pdf") for key, spec in PAPERS.items()
    }
    return {key: client.get(f"/papers/{p['id']}") for key, p in papers.items()}
