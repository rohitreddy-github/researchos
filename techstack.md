# techstack.md

# ResearchOS Technology Stack

Version: 1.0

---

# Philosophy

ResearchOS is built using modern, open-source, production-ready technologies.

Selection Criteria

* Production ready
* Large community
* Easy Docker deployment
* Strong documentation
* AI ecosystem compatibility
* Cloud-native

---

# Frontend

| Technology     | Purpose            |
| -------------- | ------------------ |
| React          | Frontend Framework |
| TypeScript     | Type Safety        |
| Vite           | Build Tool         |
| TailwindCSS    | Styling            |
| shadcn/ui      | UI Components      |
| React Router   | Routing            |
| React Query    | Server State       |
| Framer Motion  | Animations         |
| Apache ECharts | Analytics Charts   |
| React Markdown | Markdown Rendering |

---

# Backend

| Technology | Purpose             |
| ---------- | ------------------- |
| FastAPI    | REST API            |
| SQLAlchemy | ORM                 |
| Alembic    | Database Migrations |
| Pydantic   | Validation          |
| Celery     | Background Jobs     |
| Uvicorn    | ASGI Server         |

---

# AI Stack

| Technology                | Purpose            |
| ------------------------- | ------------------ |
| Sentence Transformers     | Embeddings         |
| HuggingFace Transformers  | NLP Models         |
| spaCy                     | Entity Extraction  |
| BERTopic                  | Topic Modeling     |
| scikit-learn              | Clustering & ML    |
| LangChain *(minimal use)* | Utility Components |

---

# Databases

| Technology | Purpose          |
| ---------- | ---------------- |
| PostgreSQL | Primary Database |
| Qdrant     | Vector Database  |
| Redis      | Cache & Queue    |
| MinIO      | Object Storage   |

---

# DevOps

| Technology     | Purpose           |
| -------------- | ----------------- |
| Docker         | Containerization  |
| Docker Compose | Local Development |
| GitHub Actions | CI/CD             |
| Nginx          | Reverse Proxy     |
| Prometheus     | Monitoring        |
| Grafana        | Dashboards        |

---

# Authentication

* JWT
* Refresh Tokens
* bcrypt Password Hashing
* Google OAuth (Optional)

---

# AI Models

## Embedding Model

```text
BAAI/bge-large-en-v1.5
```

## Re-ranking Model

```text
cross-encoder/ms-marco-MiniLM-L-6-v2
```

## LLM

Configurable

Supported

* OpenAI GPT
* Google Gemini
* Anthropic Claude
* Local Llama

---

# Development Tools

* Git
* GitHub
* VS Code
* Postman / Bruno
* pgAdmin
* Qdrant Dashboard

---

# Testing

Backend

* Pytest

Frontend

* Vitest
* React Testing Library

API

* FastAPI TestClient

---

# Deployment

Development

```text
Docker Compose
```

Production

```text
Linux VPS
        │
      Nginx
        │
Frontend + Backend
        │
PostgreSQL
Redis
Qdrant
MinIO
Celery
```

---

# Future Upgrades

* Kubernetes
* ArgoCD
* Loki
* Jaeger
* MLflow
* Haystack
* GraphRAG

---

# Guiding Principles

* Prefer open-source technologies.
* Keep vendor lock-in minimal.
* Build with modular, replaceable components.
* Choose proven tools over experimental ones.
* Optimize for maintainability and scalability.
