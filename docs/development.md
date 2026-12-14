# Development

## Run

Start the services and the API with live reload, then the website:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
cd frontend
npm install
npm run dev        # http://localhost:5173, passes /api on to port 8000
```

| Address | What |
|---|---|
| <http://localhost:5173> | Website with live reload |
| <http://localhost:8000/docs> | API documentation, to try requests |
| <http://localhost:9001> | Stored PDFs (MinIO) |
| <http://localhost:6333/dashboard> | Search index (Qdrant) |
| `localhost:55433` | PostgreSQL |

The worker does not reload: `docker compose restart worker` after changing it.

On a small computer, set `EMBEDDING_MODEL=BAAI/bge-small-en-v1.5` in `.env`.

## Check

```bash
cd frontend
npm run lint && npm run format:check && npm test && npm run build
```

```bash
cd backend         # Python 3.12
pip install -r requirements.txt -r requirements-dev.txt
export DATABASE_URL=postgresql://postgres:postgres@localhost:55433/researchos_test
ruff check app tests migrations && black --check app tests migrations && pytest
```

Create the empty database `researchos_test` first. **The tests delete everything in it**, so
never point them at real data. They use a small stand-in for the search models and never call
an AI provider, so `torch`, `sentence-transformers` and `spacy` can be left out.

## Where things are

```text
backend/app/
  ai/            reading PDFs, chunks, extraction, search models, AI providers, gap analysis
  api/           endpoints, sign-in, middleware
  services/      what the product does: search, chat, comparison, reviews, gaps, workspace
  repositories/  shared database queries
  models/        tables            schemas/  requests and responses
  worker/        background tasks  core/     settings, security, storage, metrics
frontend/src/
  pages/         one file per address, with the parts of large pages in folders
  components/    shared parts; ui/ holds the basic controls
  lib/           API client, queries, state, formatting
```

## Change the database

Edit the models, then create a migration and read it before you use it:

```bash
docker compose exec backend alembic revision --autogenerate -m "what changed"
docker compose exec backend python -m app.cli migrate
```

A test compares the result of all migrations with the models.

## Commands

`docker compose exec backend python -m app.cli <command>`

| Command | Does |
|---|---|
| `migrate` | Updates the database |
| `download-models` | Downloads the search models |
| `make-admin <email>` | Gives an account access to the admin pages |
| `reset-password <email>` | Asks for a new password |
| `reprocess-all` | Reads and indexes all papers again |
| `export-files`, `import-files` | Used by the backup scripts |
