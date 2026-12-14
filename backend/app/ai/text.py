"""Text helpers shared by the AI modules."""

import re
import unicodedata

_ABBREVIATIONS = (
    r"(?<!\be\.g)(?<!\bi\.e)(?<!\bet al)(?<!\bFig)(?<!\bEq)(?<!\bvs)(?<!\bcf)"
    r"(?<!\bSec)(?<!\bTab)(?<!\bDr)(?<!\bNo)(?<!\bRef)(?<!\bApprox)"
)
_SENTENCE_END = re.compile(_ABBREVIATIONS + r"[.!?](?=\s+[\"'(\[]?[A-Z0-9])")

STOPWORDS = frozenset(
    [
        "a",
        "about",
        "above",
        "after",
        "again",
        "all",
        "also",
        "although",
        "among",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "based",
        "be",
        "because",
        "been",
        "being",
        "between",
        "both",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "due",
        "during",
        "each",
        "either",
        "et",
        "few",
        "for",
        "from",
        "further",
        "had",
        "has",
        "have",
        "having",
        "he",
        "her",
        "here",
        "his",
        "how",
        "however",
        "i",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "itself",
        "may",
        "might",
        "more",
        "most",
        "must",
        "new",
        "no",
        "nor",
        "not",
        "of",
        "off",
        "on",
        "once",
        "one",
        "only",
        "or",
        "other",
        "our",
        "out",
        "over",
        "own",
        "paper",
        "papers",
        "per",
        "perform",
        "performance",
        "present",
        "proposed",
        "propose",
        "results",
        "result",
        "same",
        "several",
        "she",
        "should",
        "show",
        "shows",
        "since",
        "so",
        "some",
        "such",
        "study",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "thus",
        "to",
        "too",
        "two",
        "under",
        "until",
        "up",
        "upon",
        "use",
        "used",
        "uses",
        "using",
        "very",
        "via",
        "was",
        "we",
        "well",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "whom",
        "why",
        "will",
        "with",
        "within",
        "without",
        "would",
        "work",
        "you",
        "your",
        "approach",
        "approaches",
        "method",
        "methods",
        "model",
        "models",
    ]
)


def clean(text: str) -> str:
    """Make extracted text safe to store (PostgreSQL rejects NUL) and to search."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(
        c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cs", "Cf")
    )
    return text.strip()


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(text: str) -> list[str]:
    text = collapse(text)
    sentences, start = [], 0
    for match in _SENTENCE_END.finditer(text):
        sentences.append(text[start : match.end()].strip())
        start = match.end()
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def normalize_key(text: str) -> str:
    """A key that ignores case, accents, punctuation and spacing."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def truncate(text: str, limit: int) -> str:
    """Shorten at a word boundary."""
    text = collapse(text)
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def strip_reference_marks(text: str) -> str:
    """Remove a paper's own "[12]" markers, which would look like our citations."""
    return re.sub(r"\s?\[\d{1,3}(?:\s*[,;–-]\s*\d{1,3})*\]", "", text)


def content_words(text: str) -> set[str]:
    words = re.findall(r"[a-z][a-z0-9-]{2,}", text.lower())
    return {w for w in words if w not in STOPWORDS}
