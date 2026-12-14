# database.md

# ResearchOS Database Design

Version: 1.0

---

# Overview

ResearchOS uses PostgreSQL as its primary relational database.

Responsibilities:

* User management
* Paper metadata
* AI chat history
* Workspace
* Research intelligence
* Analytics

**UUID** should be used as the primary key for every table.

Audit fields for every table:

* id
* created_at
* updated_at

---

# Database Overview

```text
Users
 │
 ├── Papers
 │      ├── Chunks
 │      ├── Embeddings (Qdrant)
 │      ├── Entities
 │      ├── Methods
 │      ├── Datasets
 │      └── Metrics
 │
 ├── Collections
 │
 ├── Notes
 │
 ├── Chat Sessions
 │      └── Messages
 │
 ├── Literature Reviews
 │
 └── Research Projects
```

---

# Tables

## users

Stores user accounts.

Fields

* id
* name
* email
* password_hash
* avatar_url
* role
* created_at
* updated_at

---

## papers

Stores uploaded paper metadata.

Fields

* id
* user_id
* title
* abstract
* authors
* journal
* conference
* doi
* year
* keywords
* file_path
* processing_status
* created_at
* updated_at

---

## document_chunks

Stores processed text chunks.

Fields

* id
* paper_id
* page
* section
* chunk_index
* chunk_text
* embedding_id
* created_at

---

## paper_entities

Stores extracted entities.

Examples

* Models
* Algorithms
* Authors
* Organizations

Fields

* id
* paper_id
* entity
* entity_type

---

## paper_methods

Fields

* id
* paper_id
* method_name

---

## paper_datasets

Fields

* id
* paper_id
* dataset_name

---

## paper_metrics

Fields

* id
* paper_id
* metric_name
* metric_value

---

## collections

User-created paper collections.

Fields

* id
* user_id
* name
* description

---

## collection_papers

Many-to-many mapping.

Fields

* collection_id
* paper_id

---

## chat_sessions

Stores conversations.

Fields

* id
* user_id
* title
* created_at

---

## chat_messages

Fields

* id
* session_id
* role
* message
* citations
* created_at

---

## literature_reviews

Generated reviews.

Fields

* id
* user_id
* title
* topic
* content
* created_at

---

## notes

Research notes.

Fields

* id
* user_id
* paper_id
* title
* content
* created_at

---

## research_projects

Stores user research workspaces.

Fields

* id
* user_id
* title
* description
* created_at

---

## bookmarks

Fields

* id
* user_id
* paper_id

---

## search_history

Fields

* id
* user_id
* query
* searched_at

---

# Relationships

```text
User
 │
 ├── Papers
 │
 ├── Collections
 │
 ├── Chat Sessions
 │
 ├── Notes
 │
 ├── Reviews
 │
 └── Projects

Paper
 │
 ├── Chunks
 ├── Entities
 ├── Methods
 ├── Metrics
 ├── Datasets
 └── Notes
```

---

# Vector Database (Qdrant)

PostgreSQL stores metadata.

Qdrant stores:

* embedding
* chunk_id
* paper_id
* metadata

Each vector points back to its PostgreSQL record.

---

# Indexes

Create indexes on

* email
* paper title
* DOI
* publication year
* paper_id
* user_id
* collection_id

Use GIN indexes where appropriate for full-text search.

---

# Constraints

* Email must be unique.
* DOI should be unique when available.
* Every paper belongs to one user.
* Every chunk belongs to one paper.
* Every note belongs to one user.

---

# Soft Deletes

Avoid deleting user-generated data.

Add optional field:

```text
deleted_at
```

Records are hidden instead of permanently removed.

---

# Database Principles

* UUID primary keys
* Normalized schema
* Foreign key constraints
* Indexed search columns
* Audit timestamps
* Soft deletes for recoverability
* Vector embeddings stored outside PostgreSQL
