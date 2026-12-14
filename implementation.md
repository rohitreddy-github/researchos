# implementation.md

# ResearchOS Implementation Guide

Version: 1.0

---

# Overview

This document defines the implementation standards, folder structure, API conventions, deployment process, environment configuration, and coding rules for ResearchOS.

---

# Tech Stack

## Frontend

* React
* TypeScript
* Vite
* TailwindCSS
* shadcn/ui
* React Router
* React Query

---

## Backend

* FastAPI
* SQLAlchemy
* Alembic
* Pydantic
* Celery

---

## AI

* Sentence Transformers
* spaCy
* BERTopic
* HuggingFace Transformers

---

## Infrastructure

* PostgreSQL
* Redis
* Qdrant
* MinIO
* Docker
* GitHub Actions

---

# Folder Structure

```text
researchos/

├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── ai/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workers/
│   │   └── utils/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── store/
│   │   ├── types/
│   │   └── utils/
│   └── package.json
│
├── docker/
├── docs/
├── scripts/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

# Environment Variables

Backend

```env
DATABASE_URL=

REDIS_URL=

QDRANT_URL=

MINIO_ENDPOINT=

MINIO_ACCESS_KEY=

MINIO_SECRET_KEY=

JWT_SECRET=

OPENAI_API_KEY=

GOOGLE_API_KEY=
```

Frontend

```env
VITE_API_URL=
```

---

# REST API

## Authentication

```http
POST /auth/register

POST /auth/login

POST /auth/refresh

GET /users/me
```

---

## Papers

```http
POST /papers

GET /papers

GET /papers/{id}

PATCH /papers/{id}

DELETE /papers/{id}
```

---

## Search

```http
POST /search

POST /search/similar
```

---

## AI Chat

```http
POST /chat

GET /chat/history
```

---

## Comparison

```http
POST /compare
```

---

## Literature Review

```http
POST /literature-review
```

---

## Research Intelligence

```http
POST /research-intelligence

GET /research-intelligence/{id}
```

---

## Workspace

```http
POST /projects

POST /notes

GET /workspace
```

---

# API Response Format

Success

```json
{
  "success": true,
  "data": {},
  "message": "Success"
}
```

Error

```json
{
  "success": false,
  "error": {
    "code": "NOT_FOUND",
    "message": "Paper not found"
  }
}
```

---

# Background Jobs

Use Celery for

* OCR
* Text extraction
* Embedding generation
* Knowledge extraction
* Literature review generation
* Research intelligence analysis

---

# Coding Standards

Backend

* Async endpoints where possible
* Type hints everywhere
* Business logic inside services
* Database access only through repositories
* No hardcoded secrets
* Use dependency injection

Frontend

* Functional components
* Reusable UI components
* API logic inside services
* No business logic inside pages
* Strong typing

---

# Git Workflow

Main Branch

```text
main
```

Development

```text
develop
```

Feature Branches

```text
feature/auth

feature/upload

feature/rag

feature/search
```

Commit Style

```text
feat:

fix:

refactor:

docs:

test:

chore:
```

---

# Docker Services

```text
Frontend

↓

Backend

↓

PostgreSQL

↓

Redis

↓

Qdrant

↓

MinIO

↓

Celery Worker
```

Everything starts with

```bash
docker compose up
```

---

# CI/CD

GitHub Actions

Pipeline

```text
Push

↓

Lint

↓

Backend Tests

↓

Frontend Tests

↓

Build Docker Images

↓

Success
```

---

# Security

* JWT Authentication
* Password hashing (bcrypt)
* Input validation
* File validation
* Rate limiting
* Environment variables
* CORS protection

---

# Testing

Backend

* Unit Tests
* API Tests
* Integration Tests

Frontend

* Component Tests
* Manual UI Testing

AI

* Retrieval quality
* Citation validation
* Response correctness

---

# Deployment

Development

Docker Compose

Production

Linux VPS

Nginx

Docker Compose

Future

* Kubernetes
* AWS
* Azure
* Google Cloud

---

# Definition of Done

Before release ensure

* All tests pass
* No lint errors
* Docker builds successfully
* API documented
* README updated
* CI passes
* Responsive UI
* Demo video recorded

---

# Implementation Principles

* Keep modules independent.
* Prefer composition over duplication.
* Make every AI response traceable to source documents.
* Build features incrementally following the development phases.
* Optimize for maintainability before optimization.
