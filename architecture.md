# architecture.md

# ResearchOS

## System Architecture Document

Version: 1.0

---

# 1. Overview

ResearchOS is a cloud-native AI research platform designed around **modular architecture**, asynchronous AI pipelines, and production-grade engineering practices.

The system follows a **Modular Monolith** architecture with independent internal modules, making it easy to maintain while avoiding unnecessary complexity.

Core architectural principles:

* Separation of concerns
* Modular design
* Clean Architecture
* Dependency Injection
* Repository Pattern
* Async-first processing
* Event-driven background jobs
* Cloud-native deployment

---

# 2. High-Level Architecture

```text
                        ┌──────────────────────────┐
                        │      Web Frontend        │
                        │ React + TypeScript       │
                        └─────────────┬────────────┘
                                      │
                           HTTPS / REST API
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                          │
│                                                             │
│ ┌────────────┐ ┌─────────────┐ ┌──────────────────────────┐ │
│ │ Auth       │ │ Papers      │ │ AI Assistant             │ │
│ └────────────┘ └─────────────┘ └──────────────────────────┘ │
│                                                             │
│ ┌────────────┐ ┌─────────────┐ ┌──────────────────────────┐ │
│ │ Search     │ │ Workspace   │ │ Research Gap Engine      │ │
│ └────────────┘ └─────────────┘ └──────────────────────────┘ │
│                                                             │
│ ┌────────────┐ ┌─────────────┐ ┌──────────────────────────┐ │
│ │ Dashboard  │ │ Analytics   │ │ Admin                   │ │
│ └────────────┘ └─────────────┘ └──────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                │
        ┌───────┼────────┬──────────────┐
        ▼       ▼        ▼              ▼
 PostgreSQL  Qdrant   Redis        MinIO Storage
                │
                ▼
        Celery Workers
                │
                ▼
      AI Processing Pipeline
```

---

# 3. Architectural Style

ResearchOS follows:

* Clean Architecture
* Layered Architecture
* Domain Driven Design (lightweight)
* Repository Pattern
* Service Layer Pattern

Structure:

```text
Presentation

↓

Application

↓

Domain

↓

Infrastructure
```

Business logic must never depend directly on databases or external APIs.

---

# 4. Frontend Architecture

Framework

* React
* TypeScript

Libraries

* React Router
* React Query
* TailwindCSS
* shadcn/ui
* Framer Motion
* Apache ECharts

Directory structure

```text
src/

components/
pages/
layouts/
hooks/
services/
contexts/
types/
utils/
assets/
```

Responsibilities

* Authentication
* Dashboard
* Paper Library
* AI Chat
* Search
* Workspace
* Knowledge Graph
* Analytics

---

# 5. Backend Architecture

Framework

FastAPI

Folder Structure

```text
backend/

app/

api/
core/
models/
schemas/
services/
repositories/
workers/
ai/
utils/
middleware/
config/
tests/
```

Each module contains

* API
* Service
* Repository
* Models
* Schemas

---

# 6. Internal Modules

## Authentication

Responsibilities

* Login
* Register
* JWT
* OAuth
* Roles
* Sessions

---

## Paper Library

Responsibilities

* Upload
* Delete
* Metadata
* Collections
* Tags
* Favorites

---

## AI Assistant

Responsibilities

* RAG
* Prompt building
* Citation generation
* Streaming responses

---

## Search Engine

Responsibilities

* Semantic search
* Hybrid search
* Ranking
* Filtering

---

## Workspace

Responsibilities

* Notes
* Saved searches
* Research projects
* Reading lists

---

## Research Gap Engine

Responsibilities

* Topic clustering
* Limitation mining
* Trend analysis
* Gap generation
* Novelty estimation

---

## Dashboard

Responsibilities

* Statistics
* Charts
* User analytics

---

# 7. AI Processing Pipeline

Paper Upload

↓

Text Extraction

↓

OCR (if required)

↓

Cleaning

↓

Chunking

↓

Metadata Extraction

↓

Embedding Generation

↓

Vector Storage

↓

Knowledge Graph Update

↓

Ready for Search

All heavy tasks execute asynchronously.

---

# 8. AI Architecture

Main Components

### Document Processor

Extracts

* text
* tables
* metadata

---

### Embedding Service

Generates embeddings using Sentence Transformers.

Stores vectors in Qdrant.

---

### Retrieval Engine

Performs

* semantic retrieval
* metadata filtering
* hybrid ranking

---

### Prompt Builder

Creates context for the LLM using retrieved passages.

---

### Response Generator

Uses the selected LLM to produce grounded responses.

Every answer includes citations.

---

### Research Gap Engine

Pipeline

```
Indexed Papers

↓

Topic Clustering

↓

Entity Extraction

↓

Limitation Mining

↓

Trend Analysis

↓

Gap Generation

↓

Research Questions

↓

Novelty Estimation
```

---

# 9. Data Flow

User uploads PDF

↓

Stored in MinIO

↓

Background Worker

↓

Extract Text

↓

Generate Embeddings

↓

Store Metadata

↓

Update Search Index

↓

Available in Search

---

# 10. Storage Architecture

## PostgreSQL

Stores

* Users
* Papers
* Chats
* Notes
* Projects
* Collections
* Metadata
* History

---

## Qdrant

Stores

* Embeddings
* Chunk vectors
* Semantic indexes

---

## Redis

Stores

* Sessions
* Cache
* Celery queues
* Temporary state

---

## MinIO

Stores

* PDFs
* Exported reports
* Generated assets

---

# 11. Background Processing

Heavy operations never block the user.

Examples

* OCR
* Chunking
* Embedding generation
* Literature review generation
* Research gap discovery
* Report exports

Workflow

```
Request

↓

Redis Queue

↓

Celery Worker

↓

Process

↓

Store Result

↓

Notify User
```

---

# 12. Security Architecture

Authentication

* JWT
* Refresh Tokens
* Google OAuth

Authorization

* Role Based Access Control

Passwords

* bcrypt hashing

Files

* MIME validation
* Size validation
* Virus scan hook (future)

---

# 13. Cloud Architecture

Local Development

```
Docker Compose

↓

Frontend

Backend

PostgreSQL

Qdrant

Redis

MinIO
```

Production

```
Nginx

↓

Frontend

↓

FastAPI

↓

Databases

↓

Workers
```

Future

* Kubernetes deployment
* Horizontal scaling
* CDN
* Managed object storage

---

# 14. Monitoring

Prometheus

Collect

* API latency
* Worker duration
* Queue length
* AI response time
* Database queries

Grafana Dashboards

* User activity
* Search performance
* Upload throughput
* AI usage
* Worker health

---

# 15. Logging

Structured JSON logs.

Every request receives a Request ID.

Log

* uploads
* AI requests
* failures
* authentication
* worker execution

---

# 16. CI/CD

GitHub Actions

Pipeline

```
Push

↓

Lint

↓

Unit Tests

↓

Build Docker Images

↓

Security Scan

↓

Deploy (optional)
```

---

# 17. Scalability Strategy

Current

Single backend instance.

Future

Separate

* AI Workers
* Search Service
* Auth Service
* API Gateway

No code changes required because modules already have clear boundaries.

---

# 18. Design Decisions

### Why Modular Monolith?

* Faster development.
* Easier debugging.
* Simpler deployment.
* Ideal for a solo developer.
* Easy migration to microservices later.

### Why FastAPI?

* Excellent async support.
* Automatic OpenAPI docs.
* Strong typing.
* High performance.

### Why Qdrant?

* Purpose-built vector database.
* Fast semantic search.
* Easy Docker deployment.
* Open source.

### Why MinIO?

* S3-compatible.
* Works locally and in production.
* Simple migration to AWS S3 or Azure Blob later.

### Why Celery?

* Mature ecosystem.
* Reliable background processing.
* Scales independently.

---

# 19. Future Evolution

Version 2 may introduce:

* Multi-agent orchestration
* Collaborative workspaces
* Real-time collaboration
* arXiv ingestion
* DOI synchronization
* Zotero integration
* Mendeley integration
* Distributed AI workers
* Kubernetes deployment
* Multi-model LLM routing

---

# 20. Architecture Principles

* Keep AI explainable.
* Prefer evidence over generation.
* Favor simplicity over premature optimization.
* Build modules that can evolve independently.
* Treat every AI output as a hypothesis supported by citations, not as absolute truth.
* Optimize for maintainability and extensibility before complexity.
