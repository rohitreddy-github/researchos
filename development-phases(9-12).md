# development-phases.md

# Part 3

# Phase 9 — Knowledge Extraction Engine

## Objective

Convert unstructured research papers into structured knowledge that can be queried, analyzed, compared and visualized.

The Knowledge Extraction Engine serves as the foundation for every advanced AI capability inside ResearchOS.

Instead of treating papers as plain text, the system should understand what each paper contains.

---

# Pipeline

```text
Research Paper

↓

Text Chunks

↓

Named Entity Recognition

↓

Relationship Extraction

↓

Method Extraction

↓

Dataset Extraction

↓

Metric Extraction

↓

Contribution Detection

↓

Limitation Detection

↓

Future Work Detection

↓

Structured Knowledge Base
```

---

# Extracted Information

For every paper identify

### Basic Information

* Title
* Authors
* Institution
* Conference
* Journal
* DOI
* Publication Year

---

### Research Information

Extract

* Research Problem
* Research Objective
* Methodology
* Proposed Model
* Dataset
* Baseline Models
* Evaluation Metrics
* Results
* Contributions
* Limitations
* Future Work

---

### AI Techniques

Use

* spaCy
* HuggingFace Transformers
* LLM-assisted extraction

Hybrid extraction preferred over pure prompting.

---

# Database

New Tables

```text
paper_entities

paper_methods

paper_datasets

paper_metrics

paper_limitations

paper_contributions

paper_future_work
```

---

# API

```
GET /papers/{id}/knowledge

GET /papers/{id}/entities

GET /papers/{id}/methods

GET /papers/{id}/datasets
```

---

# Frontend

Paper Details page

New Tabs

* Entities
* Methods
* Datasets
* Metrics
* Contributions
* Limitations

---

# Deliverables

Every uploaded paper becomes structured data rather than just searchable text.

---

# Definition of Done

✓ Entity extraction

✓ Dataset extraction

✓ Method extraction

✓ Metrics extraction

✓ Structured database

---

# Phase 10 — Research Gap Discovery Engine

## Objective

Automatically identify promising research opportunities using evidence extracted from the indexed literature.

This is the flagship feature of ResearchOS.

---

# Important Principle

The engine **must never claim that a research idea is globally novel**.

Instead, it should state:

> "Based on the indexed literature..."

Novelty is always estimated relative to the available corpus.

---

# Engine Architecture

```text
Indexed Papers

↓

Knowledge Base

↓

Topic Clustering

↓

Trend Analysis

↓

Coverage Analysis

↓

Limitation Mining

↓

Contradiction Detection

↓

Gap Candidate Generator

↓

Research Question Generator

↓

Evidence Validation

↓

Final Report
```

---

# Stage 1

Topic Clustering

Group papers using

* BERTopic
* Embeddings
* KMeans/HDBSCAN

Example

Cluster

Edge Computing

↓

Federated Learning

↓

Cloud Security

↓

Resource Scheduling

---

# Stage 2

Trend Analysis

Identify

Growing topics

Declining topics

Emerging methods

Frequently used datasets

---

# Stage 3

Coverage Analysis

Questions

Which datasets dominate?

Which models dominate?

Which evaluation metrics dominate?

Which combinations rarely appear?

Example

95%

CNN

4%

ViT

1%

Mamba

Potential observation

Mamba remains underexplored in this corpus.

---

# Stage 4

Limitation Mining

Extract

Future Work

Limitations

Discussion

Aggregate recurring issues.

Example

"High computational cost"

appears

36 papers.

---

# Stage 5

Contradiction Detection

Example

Paper A

Transformer outperforms CNN.

Paper B

CNN outperforms Transformer.

Detect

Possible contradiction.

Display supporting evidence.

---

# Stage 6

Gap Candidate Generation

Combine

* Topic frequency
* Limitation frequency
* Missing datasets
* Missing model combinations
* Underrepresented tasks

Generate

Gap Candidates.

---

# Stage 7

Research Question Generation

Examples

Can lightweight transformers improve energy efficiency in edge devices?

Can retrieval augmentation improve federated learning privacy?

Should Mamba models be explored for IoT scheduling?

---

# Stage 8

Evidence Validation

Every recommendation must include

Supporting Papers

Supporting Paragraphs

Confidence Score

Novelty Estimate

Reasoning

---

# Output

Research Gap Dashboard

Gap Cards

Research Questions

Evidence

Trend Charts

---

# API

```
POST /research-gap/analyze

GET /research-gap

GET /research-gap/{id}
```

---

# Frontend

Interactive dashboard

Each gap card shows

Gap

↓

Supporting Evidence

↓

Confidence

↓

Related Papers

↓

Generate Literature Review

---

# Deliverables

Complete research gap discovery workflow.

---

# Definition of Done

✓ Topic clustering

✓ Limitation mining

✓ Trend analysis

✓ Gap discovery

✓ Research questions

✓ Evidence validation

---

# Phase 11 — Research Workspace

## Objective

Transform ResearchOS from a search tool into a complete research environment.

---

# Features

Projects

Collections

Reading Lists

Bookmarks

Personal Notes

Highlights

Research Ideas

Hypotheses

Task Lists

---

# Notes

Support

Markdown

Code blocks

Images

Mathematical equations

Paper references

---

# Linking

Every note can link to

Papers

Datasets

Research Gaps

Literature Reviews

Chat Sessions

---

# Research Projects

Users create

Project

↓

Attach Papers

↓

Attach Notes

↓

Attach Reviews

↓

Attach Research Questions

Everything remains connected.

---

# API

```
POST /projects

POST /notes

POST /bookmarks

GET /workspace
```

---

# Deliverables

A complete research notebook integrated with AI.

---

# Definition of Done

✓ Notes

✓ Projects

✓ Reading Lists

✓ Bookmarks

✓ Cross-linking

---

# Phase 12 — Dashboard & Analytics

## Objective

Provide actionable insights into research activity and system usage.

---

# Dashboard

Display

Uploaded Papers

Reading Time

Most Studied Topics

Recent Searches

Favorite Authors

Research Trends

Generated Reviews

Research Gaps

AI Usage

Storage Usage

---

# Charts

Topic Distribution

Publication Years

Author Frequency

Dataset Frequency

Model Usage

Research Activity

---

# Personal Insights

Example

You frequently read

Edge AI

Federated Learning

Transformers

Suggested Next Topics

TinyML

Resource Scheduling

Edge Security

---

# Admin Dashboard

System Health

Worker Queue

Processing Jobs

Storage

AI Requests

User Statistics

Error Logs

---

# API

```
GET /dashboard

GET /analytics

GET /admin/metrics
```

---

# Deliverables

Modern analytics dashboard.

---

# Definition of Done

✓ Charts

✓ Personal insights

✓ Admin metrics

✓ System statistics

---

# End of Part 3

At this point, ResearchOS becomes much more than an AI search tool.

The platform now supports:

* Structured knowledge extraction
* Evidence-backed research gap discovery
* Trend analysis
* Research question generation
* Personal research workspaces
* Analytics and insights

These capabilities provide a strong foundation for advanced research assistance while remaining explainable and grounded in the indexed literature.
