"""Application settings, loaded from environment variables (and an optional .env)."""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET_KEY = "supersecretkey_change_in_production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "ResearchOS"
    VERSION: str = "1.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"  # development | testing | production
    LOG_LEVEL: str = "INFO"
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost",
    ]

    # PostgreSQL. DATABASE_URL wins over the individual parts when set.
    DATABASE_URL: str = ""
    POSTGRES_SERVER: str = "db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "researchos"
    POSTGRES_PORT: str = "5432"

    # Object storage
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "admin"
    MINIO_SECRET_KEY: str = "password"
    MINIO_SECURE: bool = False
    MINIO_BUCKET: str = "researchos-papers"
    MAX_UPLOAD_MB: int = 50

    # Auth
    SECRET_KEY: str = DEFAULT_SECRET_KEY
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    GOOGLE_CLIENT_ID: str = ""
    RATE_LIMIT_ENABLED: bool = True

    # Redis and Qdrant
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 300
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION: str = "document_chunks"

    # Embeddings and re-ranking
    EMBEDDING_MODEL: str = "BAAI/bge-large-en-v1.5"
    EMBEDDING_DIM: int = 0  # 0 = derive from the model name
    EMBEDDING_BATCH_SIZE: int = 16
    RERANKER_ENABLED: bool = True
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Chunking, in words. 360 words is roughly 480-500 tokens, which keeps every chunk
    # inside the 512-token window of the BGE models (longer chunks are truncated).
    CHUNK_SIZE_WORDS: int = 360
    CHUNK_OVERLAP_WORDS: int = 70

    # OCR for scanned PDFs (needs the tesseract language data)
    OCR_ENABLED: bool = True
    OCR_LANGUAGE: str = "eng"

    # LLM. "auto" picks the first provider that has credentials. With "none" (or no
    # credentials) every AI feature falls back to its evidence-only mode.
    LLM_PROVIDER: str = "auto"  # auto | gemini | openai | anthropic | ollama | none
    LLM_TIMEOUT_SECONDS: int = 120
    # How long a chat may wait for the next words before the papers are quoted instead.
    LLM_STREAM_TIMEOUT_SECONDS: int = 40
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-opus-5-5"
    OLLAMA_BASE_URL: str = "http://host.docker.internal:11434/v1"
    OLLAMA_MODEL: str = "llama3.1"

    # Retrieval
    RETRIEVAL_TOP_K: int = 20
    CONTEXT_CHUNKS: int = 7

    @property
    def database_url(self) -> str:
        # The driver is named explicitly: a bare postgresql:// means psycopg 3 since
        # SQLAlchemy 2.1.
        if self.DATABASE_URL:
            return self.DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @model_validator(mode="after")
    def _require_real_secret_in_production(self) -> "Settings":
        if self.ENVIRONMENT == "production" and (
            self.SECRET_KEY == DEFAULT_SECRET_KEY or len(self.SECRET_KEY) < 32
        ):
            raise ValueError(
                "SECRET_KEY must be set to a random value of at least 32 characters "
                "when ENVIRONMENT=production"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
