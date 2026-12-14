# API

The website uses this API, and so can your own programs. The base address is
`http://localhost:3000/api/v1`. In the development setup,
<http://localhost:8000/docs> shows every field and lets you try requests.

## Sign in

```bash
curl -X POST http://localhost:3000/api/v1/auth/login \
  -d 'username=you@example.com' --data-urlencode 'password=...'
```

The answer holds an `access_token`, valid for 30 minutes, and a `refresh_token`, valid for 30
days. Send the first with every request as `Authorization: Bearer <token>`. Exchange the second
at `/auth/refresh` for a new pair; each refresh token works once.

## Conventions

- Requests and answers are JSON, except for uploads (`multipart/form-data`) and sign-in (a
  form).
- Times are in UTC. Lists with pages return `{"items": [...], "total": 42}`.
- Errors have one shape, with a message that can be shown to a person:

  ```json
  {
    "success": false,
    "error": { "code": "not_found", "message": "Paper not found", "request_id": "..." },
    "detail": "Paper not found"
  }
  ```

- `404` is also the answer for things that belong to someone else.
- `429` means too many requests. Uploads, searches, questions and everything that uses the AI
  model are limited per minute and user.

## Work in the background

Uploads, literature reviews and gap analyses answer at once and go on in the background. Ask
for their status until it is `Ready` or `Failed` (papers), or `completed` or `failed` (reviews
and analyses). `/papers/status/stream` sends the status of papers as it changes.

## Streamed answers

`POST /chat` with `{"question": "...", "session_id": null, "paper_ids": [], "collection_id":
null}` answers with server-sent events:

| `type` | Holds |
|---|---|
| `session` | `session_id`, to continue the conversation |
| `sources` | `count` of passages found |
| `token` | `text`, the next piece of the answer |
| `final` | `message`: the checked answer with `citations`, `confidence` and `mode` |
| `error` | `message` |

Always use the text of `final`: citations that do not match a source are removed there.
`/chat/ask` takes the same request and answers once, without streaming.

## Endpoints

### Authentication

| | Address | |
|---|---|---|
| POST | `/auth/register` | Register |
| POST | `/auth/login` | Login |
| GET | `/auth/providers` | Providers |
| POST | `/auth/google` | Google Login |
| POST | `/auth/refresh` | Refresh |
| POST | `/auth/logout` | Logout |
| POST | `/auth/logout-all` | Logout Everywhere |

### Users

| | Address | |
|---|---|---|
| GET | `/users/me` | Read Me |
| DELETE | `/users/me` | Delete Account |
| PATCH | `/users/me` | Update Me |
| PUT | `/users/me/preferences` | Update Preferences |
| POST | `/users/me/password` | Change Password |
| POST | `/users/me/google` | Connect Google |
| GET | `/users/me/ai-status` | Ai Status |

### Papers

| | Address | |
|---|---|---|
| POST | `/papers` | Upload Paper |
| GET | `/papers` | List Papers |
| GET | `/papers/tags` | List Tags |
| GET | `/papers/status` | Processing Status |
| GET | `/papers/status/stream` | Stream Processing Status |
| POST | `/papers/reprocess` | Process |
| POST | `/papers/process` | Process |
| POST | `/papers/retry-failed` | Retry Failed |
| GET | `/papers/{paper_id}` | Get Paper |
| PATCH | `/papers/{paper_id}` | Update Paper |
| DELETE | `/papers/{paper_id}` | Delete Paper |
| GET | `/papers/{paper_id}/file` | Download File |
| GET | `/papers/{paper_id}/related` | Related |
| GET | `/papers/{paper_id}/citations` | Citations |
| POST | `/papers/{paper_id}/reading` | Record Reading |
| GET | `/papers/{paper_id}/knowledge` | Knowledge |
| GET | `/papers/{paper_id}/entities` | Extracted entities |
| GET | `/papers/{paper_id}/methods` | Extracted methods |
| GET | `/papers/{paper_id}/datasets` | Extracted datasets |
| GET | `/papers/{paper_id}/metrics` | Extracted metrics |
| GET | `/papers/{paper_id}/contributions` | Extracted contributions |
| GET | `/papers/{paper_id}/limitations` | Extracted limitations |
| GET | `/papers/{paper_id}/future-work` | Extracted future work |

### Collections

| | Address | |
|---|---|---|
| GET | `/collections` | List Collections |
| POST | `/collections` | Create Collection |
| GET | `/collections/{collection_id}` | Get Collection |
| PATCH | `/collections/{collection_id}` | Update Collection |
| DELETE | `/collections/{collection_id}` | Delete Collection |
| POST | `/collections/{collection_id}/papers` | Add Papers |
| DELETE | `/collections/{collection_id}/papers/{paper_id}` | Remove Paper |

### Search

| | Address | |
|---|---|---|
| POST | `/search` | Search |
| POST | `/search/similar` | Similar |
| GET | `/search/history` | History |
| DELETE | `/search/history` | Clear History |
| GET | `/search/saved` | Saved Searches |
| POST | `/search/saved` | Save Search |
| DELETE | `/search/saved/{saved_id}` | Delete Saved Search |

### AI assistant

| | Address | |
|---|---|---|
| POST | `/chat` | Ask |
| POST | `/chat/ask` | Ask Without Streaming |
| POST | `/chat/{session_id}/regenerate` | Regenerate |
| GET | `/chat/history` | Conversations |
| GET | `/chat/{session_id}` | Conversation |
| PATCH | `/chat/{session_id}` | Rename Conversation |
| DELETE | `/chat/{session_id}` | Delete Conversation |

### Comparison

| | Address | |
|---|---|---|
| GET | `/compare` | List Comparisons |
| POST | `/compare` | Create Comparison |
| GET | `/compare/{comparison_id}` | Get Comparison |
| DELETE | `/compare/{comparison_id}` | Delete Comparison |
| GET | `/compare/{comparison_id}/export` | Export Comparison |

### Literature review

| | Address | |
|---|---|---|
| GET | `/literature-review` | List Reviews |
| POST | `/literature-review` | Create Review |
| GET | `/literature-review/{review_id}` | Get Review |
| PATCH | `/literature-review/{review_id}` | Rename Review |
| DELETE | `/literature-review/{review_id}` | Delete Review |
| PUT | `/literature-review/{review_id}/sections/{section_id}` | Update Section |
| GET | `/literature-review/{review_id}/export` | Export Review |

### Research gaps

| | Address | |
|---|---|---|
| POST | `/research-gap/analyze` | Analyze |
| GET | `/research-gap` | List Reports |
| GET | `/research-gap/gaps/{gap_id}` | Get Gap |
| GET | `/research-gap/{report_id}` | Get Report |
| DELETE | `/research-gap/{report_id}` | Delete Report |

### Workspace

| | Address | |
|---|---|---|
| GET | `/workspace` | Workspace |
| GET | `/projects` | List Projects |
| POST | `/projects` | Create Project |
| GET | `/projects/{project_id}` | Get Project |
| PATCH | `/projects/{project_id}` | Update Project |
| DELETE | `/projects/{project_id}` | Delete Project |
| POST | `/projects/{project_id}/items` | Attach Item |
| DELETE | `/projects/{project_id}/items/{item_id}` | Detach Item |
| POST | `/projects/{project_id}/tasks` | Add Task |
| PATCH | `/projects/{project_id}/tasks/{task_id}` | Update Task |
| DELETE | `/projects/{project_id}/tasks/{task_id}` | Delete Task |
| GET | `/notes` | List Notes |
| POST | `/notes` | Create Note |
| GET | `/notes/{note_id}` | Get Note |
| PATCH | `/notes/{note_id}` | Update Note |
| DELETE | `/notes/{note_id}` | Delete Note |
| GET | `/bookmarks` | List Bookmarks |
| POST | `/bookmarks` | Create Bookmark |
| DELETE | `/bookmarks/{bookmark_id}` | Delete Bookmark |
| GET | `/reading-list` | Reading List |
| POST | `/reading-list` | Add To Reading List |
| PATCH | `/reading-list/{item_id}` | Update Reading Item |
| DELETE | `/reading-list/{item_id}` | Remove Reading Item |

### Insights

| | Address | |
|---|---|---|
| GET | `/knowledge-graph` | Knowledge Graph |
| GET | `/citations/graph` | Citation Graph |
| GET | `/dashboard` | Dashboard |
| GET | `/analytics` | Analytics |

### Admin

| | Address | |
|---|---|---|
| GET | `/admin/metrics` | Metrics |
| GET | `/admin/users` | List Users |
| PATCH | `/admin/users/{user_id}` | Update User |

