# Design decisions

## Evidence first

Every extracted fact is stored with its sentence and page. The text of an AI model is checked
before it is stored: citations that do not refer to a passage given to the model are removed,
and an answer that cites nothing is marked as unverified. When too little is found, the answer
says so. This checks that a source exists, not that the model understood it, which is why the
supporting sentence is always one click away.

Everything also works without a model. Methods, datasets and results are recognised with
rules, a vocabulary and statistics; answers are quoted sentences. This makes the product
testable and free to run, and a failing provider never takes it down.

## Research gaps are calculated, then worded

Gaps come from counting: limitations that several papers report, combinations that should be
common but do not occur, opposite claims about the same two methods, and what authors ask for.
A model only improves the wording. So each gap can show why it exists, and the same papers give
the same gaps. A gap is a gap **in this library**; the confidence reflects how many papers
support it.

## Two search indexes

Passages and whole papers are indexed separately. Questions need passages, "similar papers"
needs papers. The scores by meaning and by words are added up with fixed weights, then the best
passages are put in order by a second model.

## Differences from the original plan

| Plan | Built | Why |
|---|---|---|
| LangChain, LlamaIndex | Own pipeline | Retrieval, prompt and checks are a few hundred lines that can be read and tested. |
| BERTopic | k-means with class-based TF-IDF | BERTopic needs hundreds of documents; a library often has twenty. |
| Every answer wrapped in `{"success", "data"}` | Only errors are wrapped | HTTP status codes already say it, and typed clients stay simple. |
| Soft delete | Real delete | Researchers expect a deleted paper and its PDF to be gone. |
| Framer Motion, shadcn/ui | CSS animations, Radix | The same behaviour and accessibility with less code to load. |
| WebSocket | Server-sent events | Messages only go from server to browser. |
| Password reset by email | Command on the server | There is no mail server in the setup. |
| API keys in the settings page | In `.env` | Keys never reach the browser or the database. |
| Versions of a paper | Duplicate check | The same file is recognised; process again after a change. |

## Known limits

- Titles, authors and references are read from the layout of the PDF. Unusual layouts can
  need a correction under "Edit details"; corrections are kept when processing again.
- The rules and the vocabulary are made for English, and know machine learning best. Other
  fields work, but fewer methods and datasets are recognised without an AI model.
- Tables and figures are not interpreted, only the text in them.
- New papers are not looked up online.
