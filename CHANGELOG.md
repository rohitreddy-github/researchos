# Changelog

## 1.1.0

### Added
- A demo that runs without a server, for example on Vercel

### Fixed
- Questions about limitations, datasets, future work or "the problem this paper solves" were
  often answered with "insufficient evidence", although the papers had been read correctly.
- Reference lists with initials before surnames, or with entries that run over several lines,
  were cut into pieces or left out. Use "Process again" on a paper to read them anew.
- Follow-up questions were missing when streaming was switched off.

## 1.0.0

The first complete version. Read [Upgrading](docs/deployment.md#upgrading-from-01) before
updating from 0.1.

### Added
- Literature reviews, comparisons, research gaps and questions, all with evidence
- Knowledge graph, citation explorer, projects, tasks, notes, bookmarks and reading list
- Analytics, admin pages, settings, dark theme and layouts for small screens
- Search by meaning and by words together, with saved searches and history
- Gemini, OpenAI, Anthropic and Ollama as AI providers, and a mode without any
- Refresh tokens, sign out everywhere, Google sign-in, rate limits
- Database migrations, monitoring, backups, tests and CI

### Changed
- Knowledge about papers is read from their text, with sentence and page. Version 0.1 stored
  made-up values.
- The website is a production build behind nginx, on port 3000 instead of 5173.
- Databases are no longer reachable from outside the Docker network.
