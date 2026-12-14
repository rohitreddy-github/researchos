"""Turns comparisons and literature reviews into Markdown, CSV and PDF files."""

import csv
import io
import re

import fitz
import markdown
from fastapi import Response

from app.core.errors import AppError
from app.models.compare import Comparison
from app.models.literature_review import LiteratureReview

_MEDIA_TYPES = {
    "md": "text/markdown; charset=utf-8",
    "csv": "text/csv; charset=utf-8",
    "pdf": "application/pdf",
}
_CSS = """
body { font-family: sans-serif; font-size: 10pt; line-height: 1.45; color: #18181b; }
h1 { font-size: 19pt; margin-bottom: 4pt; }
h2 { font-size: 14pt; margin-top: 14pt; color: #1d4ed8; }
h3 { font-size: 11.5pt; margin-top: 9pt; }
blockquote { margin-left: 10pt; color: #52525b; }
th { background-color: #f4f4f5; text-align: left; font-weight: bold; }
td, th { border: 0.5pt solid #d4d4d8; padding: 4pt; font-size: 8.5pt; vertical-align: top; }
"""


def download(content: str | bytes, name: str, extension: str) -> Response:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", name).lower()[:80].strip("-") or "export"
    return Response(
        content,
        media_type=_MEDIA_TYPES[extension],
        headers={"Content-Disposition": f'attachment; filename="{slug}.{extension}"'},
    )


def export_comparison(comparison: Comparison, extension: str) -> Response:
    name = comparison.name or "comparison"
    if extension == "csv":
        return download(_comparison_csv(comparison), name, "csv")
    if extension == "md":
        return download(comparison_markdown(comparison), name, "md")
    if extension == "pdf":
        wide = len(comparison.data.get("papers", [])) > 2
        return download(to_pdf(comparison_markdown(comparison), wide), name, "pdf")
    raise AppError("Unsupported export format.", 422)


def export_review(review: LiteratureReview, extension: str) -> Response:
    name = review.title or "literature review"
    if extension == "md":
        return download(review_markdown(review), name, "md")
    if extension == "pdf":
        return download(to_pdf(review_markdown(review)), name, "pdf")
    raise AppError("Unsupported export format.", 422)


def review_markdown(review: LiteratureReview) -> str:
    parts = [f"# {review.title or 'Literature review'}"]
    parts += [f"## {s.title}\n\n{(s.content or '').strip()}" for s in review.sections]
    return "\n\n".join(parts) + "\n"


def comparison_markdown(comparison: Comparison) -> str:
    data = comparison.data
    papers = data.get("papers", [])
    parts = [f"# {comparison.name or 'Paper comparison'}"]
    if comparison.summary:
        parts.append(f"## Executive summary\n\n{comparison.summary}")

    header = "| Category | " + " | ".join(_md_cell(p["title"]) for p in papers) + " |"
    rows = [header, "|" + " --- |" * (len(papers) + 1)]
    for row in data.get("categories", []):
        cells = [_md_cell(row["details"].get(p["id"], "")) for p in papers]
        rows.append(f"| **{row['category']}** | " + " | ".join(cells) + " |")
    parts.append("## Comparison\n\n" + "\n".join(rows))

    if differences := data.get("key_differences"):
        parts.append("## Key differences\n\n" + "\n".join(f"- {d}" for d in differences))
    if recommendation := data.get("recommendation"):
        parts.append(f"## Recommendation\n\n{recommendation}")

    sources = []
    for row in data.get("categories", []):
        for paper in papers:
            for source in (row.get("sources") or {}).get(paper["id"], [])[:1]:
                page = f", page {source['page']}" if source.get("page") else ""
                sources.append(
                    f"- **{row['category']}**, {paper['title']}{page}: “{source['text']}”"
                )
    if sources:
        parts.append("## Supporting evidence\n\n" + "\n".join(sources))
    return "\n\n".join(parts) + "\n"


def _md_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", "<br>")


def _comparison_csv(comparison: Comparison) -> str:
    papers = comparison.data.get("papers", [])
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Category", *(_csv_cell(p["title"]) for p in papers)])
    for row in comparison.data.get("categories", []):
        cells = (_csv_cell(row["details"].get(p["id"], "")) for p in papers)
        writer.writerow([row["category"], *cells])
    return "\ufeff" + buffer.getvalue()  # the BOM makes Excel read it as UTF-8


def _csv_cell(text: str) -> str:
    # A leading =, +, - or @ would be run as a formula by spreadsheet programs.
    return f"'{text}" if text[:1] in ("=", "+", "-", "@", "\t") else text


def to_pdf(text: str, landscape: bool = False) -> bytes:
    story = fitz.Story(html=f"<body>{_to_html(text)}</body>", user_css=_CSS)
    page = fitz.paper_rect("a4-l" if landscape else "a4")
    area = fitz.Rect(page.x0 + 50, page.y0 + 50, page.x1 - 50, page.y1 - 55)
    buffer = io.BytesIO()
    writer = fitz.DocumentWriter(buffer)
    more = True
    while more:
        device = writer.begin_page(page)
        more, _ = story.place(area)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()


def _to_html(text: str) -> str:
    converter = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
    # Text comes from papers, models and users: show raw HTML instead of rendering it.
    converter.preprocessors.deregister("html_block")
    converter.inlinePatterns.deregister("html")
    return converter.convert(text.replace("<br>", "\u2028")).replace("\u2028", "<br/>")
