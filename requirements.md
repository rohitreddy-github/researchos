# requirements.md

# ResearchMind AI

### Intelligent Research Discovery & Gap Analysis Platform

---

# Project Vision

ResearchMind AI is a production-grade AI platform that helps students, researchers, and professionals understand scientific literature faster and discover potential research opportunities.

Unlike existing AI research assistants that primarily summarize papers or answer questions, ResearchMind AI focuses on **research intelligence**.

The platform should:

* Organize research papers
* Understand their content
* Build semantic knowledge
* Compare multiple papers
* Generate literature reviews
* Discover research gaps
* Suggest future research directions
* Explain why those gaps exist with supporting evidence

The application should feel like a modern SaaS platform rather than a college project.

---

# Core Philosophy

This is **NOT** a ChatGPT wrapper.

This is **NOT** another PDF chatbot.

The platform should combine:

* Retrieval-Augmented Generation (RAG)
* Semantic Search
* Knowledge Graphs
* NLP
* Machine Learning
* LLM Reasoning
* Modern Cloud Architecture

Every AI output must be explainable and traceable to supporting research papers.

---

# Target Users

* Undergraduate students
* Master's students
* PhD researchers
* Professors
* Research Labs
* Industry R&D teams

---

# Tech Stack

## Frontend

* React
* TypeScript
* TailwindCSS
* React Query
* React Router
* shadcn/ui
* Framer Motion
* Apache ECharts

---

## Backend

* FastAPI
* Python 3.12+
* SQLAlchemy
* Alembic
* Pydantic

---

## AI Stack

* PyTorch
* HuggingFace Transformers
* Sentence Transformers
* LangChain
* LlamaIndex
* spaCy
* scikit-learn
* BERTopic

---

## Databases

### PostgreSQL

Stores

* users
* metadata
* chats
* history
* reports
* research gaps
* settings

---

### Qdrant

Stores

* embeddings
* semantic vectors

---

### Redis

Stores

* cache
* queues
* sessions

---

## Storage

MinIO

(S3 compatible)

Stores

* uploaded PDFs
* generated images
* exported reports

---

## Background Jobs

Celery

Redis Broker

Handles

* OCR
* embeddings
* indexing
* summarization
* report generation

---

## Monitoring

Prometheus

Grafana

---

## Deployment

Docker

Docker Compose

GitHub Actions

---

# Authentication

Support

* JWT
* Google OAuth

Users should have

* profile
* reading history
* bookmarks
* uploaded papers
* generated reports
* AI usage history

---

# Main Features

## 1. Paper Upload

Allow

* PDF upload
* drag & drop
* multiple uploads
* batch uploads

Store files inside MinIO.

Automatically detect

* title
* authors
* year
* journal
* conference
* keywords
* abstract

---

## 2. PDF Processing Pipeline

Pipeline

Upload

↓

Extract text

↓

OCR (if needed)

↓

Clean text

↓

Split into chunks

↓

Generate embeddings

↓

Store in Qdrant

↓

Store metadata in PostgreSQL

Everything should run asynchronously using Celery.

The UI should show live processing progress.

---

## 3. Semantic Search

Instead of keyword search,

Users search naturally.

Example

"Edge AI resource scheduling"

Return

* most relevant papers
* relevant sections
* confidence score

Support

* filters
* publication year
* author
* topic
* journal

---

## 4. AI Chat

Users can ask

"Explain federated learning"

"Compare transformer and CNN"

"Which paper first introduced this idea?"

Responses should always include

* citations
* paper references
* confidence score

Never hallucinate.

If information cannot be found,

say so.

---

## 5. Multi-Paper Comparison

Allow selecting multiple papers.

Generate comparison tables including

* objective
* methodology
* datasets
* architecture
* evaluation metrics
* strengths
* weaknesses
* limitations
* future work

Allow exporting comparison as PDF.

---

## 6. Literature Review Generator

Input

Topic

Example

Edge Computing

Generate

* introduction
* background
* recent work
* methodologies
* comparison
* challenges
* future directions

Every paragraph must include references.

Allow export to Markdown and PDF.

---

# Flagship Feature

# AI Research Gap Discovery Engine

This is the primary differentiator.

It should not simply prompt an LLM.

Instead use a hybrid approach.

---

## Stage 1

Extract structured information

For every paper detect

* tasks
* methods
* datasets
* metrics
* models
* limitations
* future work
* keywords

Store as structured objects.

---

## Stage 2

Cluster papers

Use embeddings

Group papers into

* Edge AI
* Cloud Computing
* Federated Learning
* Computer Vision
* NLP
* etc.

---

## Stage 3

Find contradictions

Example

Paper A

CNN performs best

Paper B

Transformer performs best

Flag possible contradiction.

Show supporting evidence.

---

## Stage 4

Mine limitations

Extract

Future Work

Limitations

Discussion

Aggregate recurring issues.

Example

High energy consumption

appears in

18 papers.

Rank limitations.

---

## Stage 5

Coverage Analysis

Determine

Which

datasets

architectures

evaluation metrics

tasks

are underrepresented.

Example

100 papers

95 use CNN

4 use Vision Transformer

1 uses Mamba

Suggest

Mamba remains relatively unexplored.

---

## Stage 6

Research Gap Detection

Using

* clustering
* statistics
* embeddings
* limitation mining

Generate candidate research gaps.

Each gap includes

title

description

supporting papers

confidence score

novelty score

---

## Stage 7

Research Question Generation

Generate

3–10 research questions.

Each question should include

* motivation
* novelty
* feasibility
* related papers
* expected impact

---

## Stage 8

Novelty Estimation

Estimate

High

Medium

Low

based on

* publication frequency
* similarity
* citation overlap
* topic saturation

Never claim a topic is globally novel.

Present this only as an estimate based on the indexed literature.

---

# Knowledge Graph

Automatically create relationships.

Example

Edge Computing

↓

Federated Learning

↓

Resource Scheduling

↓

Energy Optimization

↓

Transformers

Users should explore the graph interactively.

---

# Citation Explorer

Visualize

Paper

↓

References

↓

Referenced Papers

↓

Citation Network

Support interactive exploration.

---

# Dashboard

Modern analytics dashboard showing

* uploaded papers
* indexed papers
* AI usage
* storage usage
* reading history
* recent searches
* topic distribution
* generated summaries
* discovered research gaps

---

# User Experience

The application should resemble

Notion

*

Perplexity

*

Semantic Scholar

*

GitHub

Design goals

* clean
* minimal
* premium
* responsive
* accessible

Support

* dark mode
* light mode
* mobile responsiveness

---

# Cloud Architecture

The application should use a production-style architecture.

Frontend

↓

FastAPI API

↓

Authentication

↓

Business Services

↓

Celery Workers

↓

PostgreSQL

Qdrant

Redis

MinIO

Each component should be Dockerized.

Use Docker Compose for local development.

Design services to be independently scalable in the future.

---

# API Design

REST APIs

Examples

POST /papers/upload

GET /papers

POST /chat

POST /compare

POST /literature-review

GET /research-gaps

POST /research-question

GET /dashboard

---

# Security

* JWT Authentication
* Password hashing
* Input validation
* File validation
* Rate limiting
* Role-based access control
* Secure file storage

---

# Performance Goals

Semantic Search

< 2 seconds

Chat

< 10 seconds

Paper Upload

Background processing

Support

100 concurrent users (design target)

---

# Logging

Use structured logging.

Record

* uploads
* searches
* AI requests
* failures
* background jobs

---

# Testing

Include

* Unit Tests
* Integration Tests
* API Tests

Target

> 80% backend test coverage.

---

# CI/CD

GitHub Actions should

* lint code
* run tests
* build Docker images
* validate migrations
* generate artifacts

---

# Future Scope

* arXiv integration
* DOI lookup
* Zotero integration
* Mendeley integration
* ORCID login
* Multi-language papers
* Multi-modal papers
* Voice research assistant
* Collaborative workspaces
* Team projects
* AI-powered peer review assistant

---

# Coding Standards

* Clean Architecture
* SOLID principles
* Repository pattern where appropriate
* Type hints throughout the backend
* Modular services
* Environment-based configuration
* Comprehensive documentation
* OpenAPI documentation generated automatically

---

# Success Criteria

The project should demonstrate:

* Production-grade software engineering
* Modern AI engineering
* Cloud-native architectural thinking
* Explainable AI outputs
* Strong documentation
* Maintainability
* Extensibility

The final deliverable should be polished enough to be used as:

1. A flagship portfolio project.
2. The foundation for an undergraduate research paper.
3. A strong demonstration of software engineering and AI skills for graduate admissions and technical interviews.
