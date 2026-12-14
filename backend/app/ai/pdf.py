"""PDF parsing: text, sections, bibliographic metadata and the reference list."""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import pairwise
from string import capwords

import fitz  # PyMuPDF

from app.ai.text import clean, collapse, normalize_key
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

REFERENCES = "References"

_SECTION_NAMES = {
    "abstract": "Abstract",
    "introduction": "Introduction",
    "background": "Background",
    "related work": "Related Work",
    "related works": "Related Work",
    "literature review": "Related Work",
    "background and related work": "Related Work",
    "preliminaries": "Background",
    "method": "Methods",
    "methods": "Methods",
    "methodology": "Methods",
    "materials and methods": "Methods",
    "proposed method": "Methods",
    "approach": "Methods",
    "our approach": "Methods",
    "our method": "Methods",
    "model": "Methods",
    "model architecture": "Architecture",
    "architecture": "Architecture",
    "system design": "Architecture",
    "training": "Training",
    "data": "Data",
    "dataset": "Data",
    "datasets": "Data",
    "experiments": "Experiments",
    "experimental setup": "Experiments",
    "experimental results": "Results",
    "evaluation": "Experiments",
    "results": "Results",
    "results and discussion": "Results",
    "discussion": "Discussion",
    "limitations": "Limitations",
    "limitations and future work": "Limitations",
    "limitation": "Limitations",
    "future work": "Future Work",
    "future directions": "Future Work",
    "conclusion": "Conclusion",
    "conclusions": "Conclusion",
    "conclusion and future work": "Conclusion",
    "conclusions and future work": "Conclusion",
    "references": REFERENCES,
    "bibliography": REFERENCES,
    "literature cited": REFERENCES,
    "acknowledgment": "Acknowledgments",
    "acknowledgments": "Acknowledgments",
    "acknowledgement": "Acknowledgments",
    "acknowledgements": "Acknowledgments",
    "appendix": "Appendix",
    "appendices": "Appendix",
    "supplementary material": "Appendix",
}
_STANDARD_SECTIONS = frozenset(_SECTION_NAMES.values())
# Sections that often have no number in papers that number all others.
_UNNUMBERED_SECTIONS = frozenset(
    [
        "Abstract",
        "Related Work",
        "Limitations",
        "Conclusion",
        "Acknowledgments",
        "Appendix",
        REFERENCES,
    ]
)
_NUMBERED = re.compile(
    r"^(\d{1,2}(?:\.\d{1,2}){0,3}\.?|[IVX]{1,5}\.|[A-Z](?:\.\d{1,2}){0,3}\.|"
    r"[A-Z](?:\.\d{1,2}){1,3})\s+(.+)$"
)
_SECTION_NUMBER = re.compile(r"(?:\d{1,2}|[A-Z])(?:\.\d{1,2}){0,3}\.?")
_INLINE_HEADING = re.compile(
    r"^(abstract|summary|keywords|key words|index terms)\s*[—–:.\-]+\s*(.*)$", re.I
)
_AFFILIATION = re.compile(
    r"universit|department|dept\b|institut|laborator|\blab\b|\blabs\b|school|college|"
    r"faculty|\binc\b|\bllc\b|\bltd\b|corporation|research|cent(?:er|re)\b|academy|"
    r"\busa\b|\buk\b|china|india|germany|france|canada|street|avenue|email|e-mail|"
    r"google|microsoft|facebook|\bmeta\b|openai|deepmind|amazon|nvidia|permission|"
    r"copyright|licen[cs]e|conference|proceedings|journal",
    re.I,
)
_NAME_TOKEN = re.compile(
    r"^(?:[A-ZÀ-ÖØ-Þ][\w'’\-]*\.?|[A-Z]\.(?:-?[A-Z]\.)*|de|da|di|del|der|den|van|von|la|"
    r"le|el|bin|ibn|dos|du|ten|ter|y|e)$"
)
_DOI = re.compile(r"\b10\.\d{4,9}/[^\s\"'<>\]]+", re.I)
_CONFERENCES = (
    "NeurIPS|NIPS|ICML|ICLR|CVPR|ICCV|ECCV|ACL|NAACL|EMNLP|AAAI|IJCAI|KDD|SIGIR|WWW|"
    "INTERSPEECH|ICASSP|SIGMOD|VLDB|OSDI|SOSP|NSDI|MICCAI|CHI|AISTATS|COLING|MLSys"
)
_VENUE_CONFERENCE = re.compile(
    rf"((?:In )?Proceedings of [^.\n]{{5,140}}"
    rf"|\d+(?:st|nd|rd|th) (?:[A-Z][\w&/-]* ){{0,6}}(?:Conference|Workshop|Symposium)"
    rf"[^.\n]{{0,110}}"
    rf"|(?:International|Annual|European) (?:[A-Z][\w&/-]* ){{0,5}}"
    rf"(?:Conference|Workshop|Symposium)[^.\n]{{0,110}}"
    rf"|\b(?:{_CONFERENCES})[ ']+(?:20)?\d{{2}}\b)"
)
_VENUE_JOURNAL = re.compile(
    r"((?:IEEE|ACM) Transactions on [A-Z][\w &]{3,80}"
    r"|IEEE [A-Z][\w &]{3,50} Journal"
    r"|(?:International )?Journal of [A-Z][\w &]{3,80}"
    r"|[A-Z][\w&]+(?: [A-Z][\w&]+){0,4} Journal\b)"
)


class UnreadablePDFError(Exception):
    """The file can never be processed, so retrying is pointless."""


@dataclass
class Block:
    """A paragraph of body text."""

    text: str
    page: int
    section: str | None


@dataclass
class Reference:
    raw_text: str
    title: str | None = None
    authors: str | None = None
    year: int | None = None
    doi: str | None = None

    @property
    def title_key(self) -> str | None:
        key = normalize_key(self.title) if self.title else ""
        return key[:250] or None


@dataclass
class Metadata:
    title: str | None = None
    authors: str | None = None
    abstract: str | None = None
    keywords: str | None = None
    doi: str | None = None
    year: int | None = None
    journal: str | None = None
    conference: str | None = None


@dataclass
class ParsedDocument:
    blocks: list[Block]
    page_count: int
    used_ocr: bool
    metadata: Metadata
    references: list[Reference] = field(default_factory=list)


@dataclass
class _Line:
    text: str
    page: int
    size: float
    peak_size: float  # largest span; small-caps headings mix two sizes in one line
    bold: bool
    top: float  # vertical position, 0 (top) to 1 (bottom)
    ends_block: bool = False


def parse_pdf(path: str) -> ParsedDocument:
    try:
        doc = fitz.open(path, filetype="pdf")
    except (fitz.FileDataError, fitz.EmptyFileError, RuntimeError) as exc:
        raise UnreadablePDFError("This file is damaged or is not a PDF.") from exc
    with doc:
        if doc.needs_pass:
            raise UnreadablePDFError(
                "This PDF is password protected. Remove the password and try again."
            )
        if doc.page_count == 0:
            raise UnreadablePDFError("This PDF has no pages.")

        lines: list[_Line] = []
        margin_text: list[str] = []
        used_ocr = False
        for page in doc:
            page_lines, rotated, ocr = _read_page(page)
            lines.extend(page_lines)
            margin_text.extend(rotated)
            used_ocr = used_ocr or ocr

        info = doc.metadata or {}
        page_count = doc.page_count

    if sum(len(line.text) for line in lines) < 50:
        raise UnreadablePDFError(
            "No readable text was found. If this is a scanned document, make sure OCR "
            "is enabled and the scan is legible."
        )

    first_page = [line for line in lines if line.page == 1]
    lines = _drop_running_headers(lines, page_count)
    blocks, keywords, reference_lines = _build_blocks(lines)
    # In short papers the bibliography is on page 1, and its venues are not ours.
    cited = {id(line) for line in reference_lines}
    first_page = [line for line in first_page if id(line) not in cited]
    body = [b for b in blocks if b.section != REFERENCES]
    metadata = _extract_metadata(first_page, body, margin_text, info)
    metadata.keywords = keywords
    return ParsedDocument(
        blocks=body,
        page_count=page_count,
        used_ocr=used_ocr,
        metadata=metadata,
        references=_parse_references(reference_lines),
    )


# --- Reading ---------------------------------------------------------------------


def _read_page(page: fitz.Page) -> tuple[list[_Line], list[str], bool]:
    flags = fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES
    content = page.get_text("dict", flags=flags)
    used_ocr = False
    if settings.OCR_ENABLED and _char_count(content) < 40 and page.get_images():
        try:
            textpage = page.get_textpage_ocr(
                language=settings.OCR_LANGUAGE, dpi=200, full=True
            )
            content = page.get_text("dict", textpage=textpage, flags=flags)
            used_ocr = True
        except RuntimeError as exc:
            logger.warning(
                "OCR unavailable", extra={"page": page.number + 1, "error": str(exc)}
            )

    height = page.rect.height or 1
    lines: list[_Line] = []
    rotated: list[str] = []
    for block in content["blocks"]:
        last: _Line | None = None
        for raw in block.get("lines", []):
            spans = [s for s in raw["spans"] if s["text"].strip()]
            text = clean("".join(s["text"] for s in raw["spans"]))
            if not spans or not text:
                continue
            if abs(raw["dir"][0] - 1) > 0.01:  # e.g. the arXiv stamp in the margin
                rotated.append(text)
                continue
            largest = max(spans, key=lambda s: len(s["text"]))
            last = _Line(
                text=text,
                page=page.number + 1,
                size=round(largest["size"], 1),
                peak_size=round(max(s["size"] for s in spans), 1),
                bold=bool(largest["flags"] & 16) or "bold" in largest["font"].lower(),
                top=raw["bbox"][1] / height,
            )
            if lines and _belongs_to_number(lines[-1], last):
                number = lines.pop().text
                bare_letter = len(number) == 1 and number.isalpha()
                last.text = f"{number}{'.' if bare_letter else ''} {last.text}"
            lines.append(last)
        if last:
            last.ends_block = True
    return lines, rotated, used_ocr


def _belongs_to_number(number: _Line, title: _Line) -> bool:
    """LaTeX puts a wide gap after a section number, which splits the heading in two."""
    return (
        _SECTION_NUMBER.fullmatch(number.text) is not None
        and not number.ends_block
        and number.page == title.page
        and abs(number.top - title.top) < 0.004
        and number.size == title.peak_size
        and (number.bold == title.bold)
        and title.text[:1].isupper()
    )


def _char_count(content: dict) -> int:
    return sum(
        len(span["text"].strip())
        for block in content["blocks"]
        for line in block.get("lines", [])
        for span in line["spans"]
    )


def _drop_running_headers(lines: list[_Line], page_count: int) -> list[_Line]:
    """Remove page numbers and text repeated at the edge of many pages."""

    def key(line: _Line) -> str:
        return re.sub(r"\d+", "#", line.text.lower())

    def in_margin(line: _Line) -> bool:
        return line.top < 0.09 or line.top > 0.9

    pages_by_key: dict[str, set[int]] = {}
    for line in lines:
        if in_margin(line):
            pages_by_key.setdefault(key(line), set()).add(line.page)
    threshold = max(3, page_count * 0.4)
    repeated = {k for k, pages in pages_by_key.items() if len(pages) >= threshold}

    kept = []
    for line in lines:
        if in_margin(line) and (
            key(line) in repeated or re.fullmatch(r"[\divxl\s\-–|/.]{1,9}", line.text)
        ):
            if kept and line.ends_block:
                kept[-1].ends_block = True
            continue
        kept.append(line)
    return kept


# --- Structure -------------------------------------------------------------------


class _Outline:
    """Recognises headings, given the sections that came before them."""

    def __init__(self, body_size: float) -> None:
        self.body_size = body_size
        self.section: str | None = None  # None in the front matter
        self._chapter: str | None = None  # the top-level section around it
        self._numbered = False  # whether this paper numbers its sections

    def enter(self, line: _Line) -> bool:
        """Move to a new section if this line is a heading."""
        text = line.text.strip()
        if not 3 <= len(text) <= 90:
            return False
        match = _NUMBERED.match(text)
        if match and self.section is None and text[0].isalpha():
            match = None  # "H. Brendan McMahan" is an author, not appendix H
        title = (match.group(2) if match else text).strip().rstrip(":.")
        subsection = bool(match) and "." in match.group(1).rstrip(".")

        emphasised = self._is_emphasised(line, title)
        name = self._known_name(title, bool(match))
        if name is None and emphasised and re.match(r"appendix\b", title, re.I):
            name = "Appendix"
        elif name is None and match and emphasised:
            if self.section in (REFERENCES, "Appendix"):
                # Only an appendix follows the bibliography; a number there is a list item.
                name = "Appendix" if text[0].isalpha() else None
            elif subsection and self._chapter in _STANDARD_SECTIONS:
                name = self._chapter  # "5.3 Optimizer" is still part of "Training"
            else:
                small_caps = line.peak_size > line.size and title.isupper()
                name = capwords(title) if small_caps else title
        if name is None:
            return False
        self.section = name
        if not subsection:
            self._chapter = name
        self._numbered = self._numbered or bool(match)
        return True

    def _known_name(self, title: str, has_number: bool) -> str | None:
        name = _SECTION_NAMES.get(normalize_key(title))
        if self._numbered and not has_number and name not in _UNNUMBERED_SECTIONS:
            return None  # "Method" or "Results" at the top of a table column
        return name

    def _is_emphasised(self, line: _Line, title: str) -> bool:
        small_caps = line.peak_size > line.size and title.isupper()
        return (
            (line.bold or line.size > self.body_size * 1.08 or small_caps)
            and title[:1].isupper()
            and len(title.split()) <= 12
            and sum(c.isalpha() for c in title) >= len(title) * 0.6
            and not line.text.rstrip().endswith((",", ";"))
        )


def _build_blocks(
    lines: list[_Line],
) -> tuple[list[Block], str | None, list[_Line]]:
    sizes: Counter[float] = Counter()
    for line in lines:
        sizes[line.size] += len(line.text)
    body_size = sizes.most_common(1)[0][0] if sizes else 10.0

    blocks: list[Block] = []
    reference_lines: list[_Line] = []
    keywords: str | None = None
    outline = _Outline(body_size)
    section: str | None = None
    paragraph: list[str] = []
    start_page = 1
    collecting_keywords = False
    vocabulary = _vocabulary(lines)

    def flush() -> None:
        nonlocal paragraph, keywords, collecting_keywords
        text = _join_lines(paragraph, vocabulary)
        paragraph = []
        if not text:
            return
        if collecting_keywords:
            keywords = keywords or text.rstrip(".")[:500]
            collecting_keywords = False
        else:
            blocks.append(Block(text=text, page=start_page, section=section))

    for line in lines:
        inline = _INLINE_HEADING.match(line.text)
        if inline:
            flush()
            label, rest = inline.group(1).lower(), inline.group(2)
            if label in ("abstract", "summary"):
                section = outline.section = "Abstract"
            else:
                collecting_keywords = True
            paragraph, start_page = ([rest] if rest else []), line.page
            if line.ends_block and rest:
                flush()
            continue

        if outline.enter(line):
            flush()
            collecting_keywords = False
            section = outline.section
            continue

        if section == REFERENCES:
            reference_lines.append(line)
            continue
        if not paragraph:
            start_page = line.page
        paragraph.append(line.text)
        if line.ends_block:
            flush()
    flush()
    return blocks, keywords, reference_lines


_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")


def _vocabulary(lines: list[_Line]) -> set[str]:
    """Words the document uses in the middle of a line, where nothing is broken."""
    return {
        word.lower()
        for line in lines
        for word in _WORD.findall(re.sub(r"\S+-$", "", line.text))
    }


def _join_lines(lines: list[str], vocabulary: set[str] = frozenset()) -> str:
    text = ""
    for line in lines:
        line = line.strip()
        if text.endswith("-") and line[:1].isalpha():
            text = _join_hyphenated(text, line, vocabulary)
        else:
            text = f"{text} {line}" if text else line
    return collapse(text)


def _join_hyphenated(text: str, line: str, vocabulary: set[str]) -> str:
    """Decide whether a hyphen at a line break belongs to the word."""
    left = re.search(r"([^\W\d_]+(?:-[^\W\d_]+)*)-$", text)
    right = _WORD.match(line)
    if not left or not right:
        return text + line
    first, second = left.group(1).lower(), right.group(0).lower()
    if first + second in vocabulary:
        return text[:-1] + line
    same_case = text[-2].islower() == line[0].islower()
    compound = (
        f"{first}-{second}" in vocabulary
        or "-" in first
        or "-" in second
        or not same_case
        or (len(first) > 2 and first in vocabulary and second in vocabulary)
    )
    return text + line if compound else text[:-1] + line


# --- Metadata --------------------------------------------------------------------


def _extract_metadata(
    first_page: list[_Line], body: list[Block], margin: list[str], info: dict
) -> Metadata:
    title, title_end = _detect_title(first_page, info.get("title") or "")
    front = "\n".join(line.text for line in first_page)
    front_joined = _join_lines([line.text for line in first_page], _vocabulary(first_page))

    abstract_blocks = [b.text for b in body if b.section == "Abstract" and b.page <= 2]
    abstract = collapse(" ".join(abstract_blocks))[:5000] or None

    doi_match = _DOI.search(front) or _DOI.search(" ".join(margin))
    conference = _VENUE_CONFERENCE.search(front_joined)
    journal = _VENUE_JOURNAL.search(front_joined)
    venue = conference or journal
    return Metadata(
        title=title,
        authors=_detect_authors(first_page[title_end:]),
        abstract=abstract,
        doi=normalize_doi(doi_match.group(0)) if doi_match else None,
        year=_detect_year(
            venue.group(1) if venue else "",
            front,
            margin,
            info.get("creationDate") or "",
        ),
        conference=_tidy_venue(conference.group(1)) if conference else None,
        journal=_tidy_venue(journal.group(1)) if journal and not conference else None,
    )


def _tidy_venue(text: str) -> str:
    return re.sub(r"^In ", "", collapse(text)).strip(" ,;")[:250]


def normalize_doi(doi: str) -> str:
    doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", doi.strip(), flags=re.I)
    return doi.rstrip(".,;:)").lower()


def _detect_title(lines: list[_Line], embedded: str) -> tuple[str | None, int]:
    """The title is the largest text in the upper part of the first page."""
    candidates = [
        (i, line)
        for i, line in enumerate(lines)
        if line.top < 0.6
        and len(line.text) > 2
        and not re.match(r"^(?:arxiv|doi|https?:|vol\b|issn)", line.text, re.I)
    ]
    vocabulary = _vocabulary(lines)
    for size in sorted({line.peak_size for _, line in candidates}, reverse=True)[:3]:
        picked: list[str] = []
        end = 0
        for i, line in candidates:
            if abs(line.peak_size - size) <= 0.6:
                if picked and i > end + 1:
                    break
                picked.append(line.text)
                end = i
        title = _join_lines(picked, vocabulary)
        if 12 <= len(title) <= 350 and len(title.split()) >= 2:
            return title.rstrip("*†‡ "), end + 1
    embedded = collapse(clean(embedded))
    junk = re.search(
        r"microsoft word|untitled|\.(?:docx?|tex|dvi|pdf|indd)\b", embedded, re.I
    )
    if len(embedded) >= 12 and not junk:
        return embedded, 0
    return None, 0


def _detect_authors(lines: list[_Line]) -> str | None:
    names: list[str] = []
    for line in lines[:40]:
        text = line.text.strip()
        if _INLINE_HEADING.match(text) or normalize_key(text) in (
            "abstract",
            "introduction",
        ):
            break
        if "@" in text or _AFFILIATION.search(text):
            continue
        # Drop footnote markers such as 1, *, † that follow names.
        text = re.sub(r"[\d*†‡§¶∗#]+", " ", text)
        for part in re.split(r",|;|&|•|·|\band\b", text):
            part = collapse(part).strip(" .")
            tokens = part.split()
            is_name = 2 <= len(tokens) <= 5 and all(_NAME_TOKEN.match(t) for t in tokens)
            if is_name and part not in names:
                names.append(part)
        if len(names) >= 30:
            break
    return ", ".join(names) or None


def _detect_year(
    venue: str, front: str, margin: list[str], creation_date: str
) -> int | None:
    """Publication year, preferring the venue over the date a preprint was revised."""
    latest = datetime.now(UTC).year + 1

    def valid(value: str) -> int | None:
        year = int(value)
        return year if 1900 <= year <= latest else None

    in_venue = re.search(r"\b((?:19|20)\d{2})\b", venue)
    if in_venue and (year := valid(in_venue.group(1))):
        return year
    # An arXiv id starts with the year and month of the first submission. The date
    # printed next to it belongs to the latest revision.
    arxiv = re.search(r"arXiv:(\d{2})(?:0\d|1[0-2])\.\d{4,5}", " ".join([*margin, front]))
    if arxiv and (year := valid(f"20{arxiv.group(1)}")):
        return year
    labelled = re.search(
        r"(?:©|\(c\)|copyright|published|accepted|conference|proceedings|"
        rf"{_CONFERENCES})[^\n]{{0,80}}?\b((?:19|20)\d{{2}})\b",
        front,
        re.I,
    )
    if labelled and (year := valid(labelled.group(1))):
        return year
    created = re.search(r"((?:19|20)\d{2})", creation_date[:8])
    if created and (year := valid(created.group(1))):
        return year
    return None


# --- References ------------------------------------------------------------------


def _parse_references(lines: list[_Line]) -> list[Reference]:
    if not lines:
        return []
    vocabulary = _vocabulary(lines)
    text = "\n".join(line.text for line in lines)
    numbering = ((r"^\s*\[(\d{1,3})\]\s*", 1), (r"^\s*(\d{1,3})\.\s+(?=\D)", 3))
    for pattern, minimum in numbering:
        parts = re.split(pattern, text, flags=re.M)
        numbers = [int(n) for n in parts[1::2]]
        # The last line of a page range ("257-" "264.") is no number of a list.
        counted = sum(b == a + 1 for a, b in pairwise(numbers))
        if len(numbers) >= minimum and counted >= len(numbers) // 2:
            entries = parts[2::2]
            break
    else:
        entries = _split_unnumbered(lines)

    references = []
    for entry in entries:
        raw = _join_lines(entry.splitlines(), vocabulary)
        if 20 <= len(raw) <= 1500 and re.search(r"[A-Za-z]{3}", raw):
            references.append(_parse_reference(raw[:800]))
    return references[:500]


_FIELD_END = r"(?<=[\w)][a-z0-9)\]])[.?!]\s+"
_VENUE_START = re.compile(
    r"(?:In|CoRR|[Aa]r[Xx]iv|Proceedings|Technical report|URL|Association for"
    r"|Curran Associates|IEEE|ACM|Springer)\b"
)
_YEAR_FIELD = re.compile(r"\(?(?:19|20)\d{2}[a-z]?\)?\.?")


def _split_unnumbered(lines: list[_Line]) -> list[str]:
    """Author-year lists: an entry starts with a name after a finished entry."""
    surname = r"[A-ZÀ-ÖØ-Þ][\w'’\-]+"
    starts = re.compile(
        rf"^(?:{surname}(?:,| [A-Z]\.| [A-Z][a-z]+[ ,])"
        rf"|(?:[A-Z]\.[ -]?)+{surname}(?:,|\.| and\b))"
    )
    entries: list[list[str]] = []
    finished = True
    for line in lines:
        begins = starts.match(line.text) and not _VENUE_START.match(line.text)
        if (finished and begins) or not entries:
            entries.append([])
        entries[-1].append(line.text)
        finished = _is_finished(" ".join(entries[-1]).rstrip(), line.ends_block)
    return ["\n".join(entry) for entry in entries]


def _is_finished(entry: str, ends_block: bool) -> bool:
    """Whether a reference can end here, and not after an initial or just the year."""
    if re.search(r"(?:\b[A-Z]\.|[,\-–&]|\band)$", entry):
        return False
    fields = re.split(_FIELD_END, entry)
    if len(fields) <= 2 and _YEAR_FIELD.fullmatch(fields[-1]):
        return False
    return ends_block or entry.endswith((".", "]"))


def _parse_reference(raw: str) -> Reference:
    ref = Reference(raw_text=raw)
    if doi := _DOI.search(raw):
        ref.doi = normalize_doi(doi.group(0))

    years = re.findall(r"(?<![\d.:/-])((?:19|20)\d{2})[a-z]?(?![\d/-])", raw)
    if years:
        bracketed = re.search(r"\(((?:19|20)\d{2})[a-z]?\)", raw)
        ref.year = int(bracketed.group(1) if bracketed else years[-1])

    quoted = re.search(r"[“\"]([^”\"]{8,300})[”\"]", raw)
    if quoted:
        ref.title = quoted.group(1).strip(" ,.")
        ref.authors = raw[: quoted.start()].strip(" ,.") or None
        return ref

    # A full stop ends a field only after a word, not after an initial ("J. Smith").
    fields = [f.strip() for f in re.split(_FIELD_END, raw) if f.strip()]
    if len(fields) >= 2:
        ref.authors = re.sub(r"\(?(?:19|20)\d{2}[a-z]?\)?$", "", fields[0]).strip(" ,.(")
        position = 2 if _YEAR_FIELD.fullmatch(fields[1]) else 1
        if len(fields) > position:
            candidate = fields[position].strip(" ,.")
            if _VENUE_START.match(candidate):
                # The title was not separated from the authors; it comes last there.
                authors, _, candidate = ref.authors.rpartition(". ")
                ref.authors = authors or ref.authors
            if 8 <= len(candidate) <= 300:
                ref.title = candidate
    return ref
