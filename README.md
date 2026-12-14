# ResearchOS

ResearchOS turns a pile of research PDFs into a library you can search, question and
compare. Every statement it makes points to the sentence in your papers it is based on.

**[Open the demo](https://researchos-phi.vercel.app)**, no account needed. It shows eight
well-known papers with prepared answers. To use your own papers,
[run ResearchOS on your computer](#start).

![An answer in ResearchOS, with the passage behind a citation](docs/images/answer.png)

| | |
|---|---|
| ![Dashboard](docs/images/dashboard.png) | ![Knowledge graph](docs/images/graph.png) |
| ![Comparison of three papers](docs/images/comparison.png) | ![Research gaps](docs/images/gaps.png) |

- **Library:** upload PDFs, also scanned ones. Title, authors, year, references, methods,
  datasets, results and limitations are read from the text.
- **Search:** finds passages by meaning and by exact words.
- **AI assistant:** answers from one paper, a collection or the whole library. Select a
  citation to see the supporting sentence and open its PDF page.
- **Compare papers:** two to six papers side by side, with sources. Export as PDF, Markdown
  or CSV.
- **Literature reviews:** a cited draft that you can edit and export.
- **Research intelligence:** trends, contradictions, repeated limitations and untried
  combinations, each with its evidence and research questions to start from.
- **Knowledge graph and citations:** how papers, topics, methods and people connect.
- **Workspace:** projects, tasks, notes with formulas and tables, bookmarks, reading list.

It works without an AI model too: answers, reviews and comparisons are then put together
from sentences in your papers.

## Start

You need [Docker](https://docs.docker.com/get-docker/) with Compose 2.24 or later, about
10 GB of disk space and 8 GB of free memory (4 GB with the small search model).

```bash
git clone https://github.com/rohitreddy-github/researchos.git
cd researchos
cp .env.example .env         # add GOOGLE_API_KEY, or another provider, for AI answers
docker compose up -d --build
```

Open <http://localhost:3000> and create an account. The first start takes several minutes,
because the search models are downloaded (about 1.5 GB).

To see the admin pages, give your account the role:

```bash
docker compose exec backend python -m app.cli make-admin you@example.com
```

**Coming from version 0.1?** Read [Upgrading](docs/deployment.md#upgrading-from-01) first.

## How it works

```text
Browser ── nginx ──┬── website (React)
                   └── API (FastAPI) ──┬── PostgreSQL   users, papers, notes, results
                          │            ├── Qdrant       search by meaning
                        Redis          ├── MinIO        the PDFs
                          │            └── AI model     Gemini, OpenAI, Claude or Ollama
                        worker (Celery): reads papers, writes reviews, looks for gaps
```

| Folder | Content |
|---|---|
| `backend/` | API, worker, database migrations and tests (Python) |
| `frontend/` | Website and its tests (React, TypeScript) |
| `docker/` | Images, nginx and monitoring |
| `scripts/` | Backup and restore |
| `docs/` | The documentation below |

## Documentation

- [Development](docs/development.md): run, test and change the code
- [Deployment](docs/deployment.md): settings, HTTPS, monitoring, backups, upgrading
- [API](docs/api.md): endpoints and conventions
- [The demo](frontend/demo/README.md): how it works without a server, and its sample papers
- [Design decisions](docs/decisions.md): why it is built this way, and where it differs from
  the original plan

The original plan is in `requirements.md`, `architecture.md`, `database.md`, `ai-engine.md`,
`ui-design.md`, `techstack.md`, `implementation.md` and the `development-phases` files.

## Privacy

Papers, notes and questions stay on your server, with one exception: when an AI model is set
up, your question and the passages needed to answer it are sent to its provider. Use Ollama,
or no model, to keep everything local.

## License

[MIT](LICENSE). The papers in the demo are published under CC BY 4.0, see
[their list](frontend/demo/README.md#the-papers). PyMuPDF, which reads the PDFs, is licensed under the AGPL: check its terms
before you offer a modified version as a service.
