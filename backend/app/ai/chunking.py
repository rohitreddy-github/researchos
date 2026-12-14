"""Splits a parsed paper into overlapping passages that fit the embedding model."""

from dataclasses import dataclass

from app.ai.pdf import Block
from app.core.config import settings


@dataclass
class Chunk:
    text: str
    page: int
    section: str | None
    index: int


def chunk_blocks(
    blocks: list[Block], size: int | None = None, overlap: int | None = None
) -> list[Chunk]:
    """Window over the words of each section.

    Chunks do not cross section boundaries (except that tiny sections are folded into the
    one before them), and each reports the page on which it starts.
    """
    size = size or settings.CHUNK_SIZE_WORDS
    overlap = settings.CHUNK_OVERLAP_WORDS if overlap is None else overlap
    if overlap >= size:
        raise ValueError("Chunk overlap must be smaller than the chunk size")

    chunks: list[Chunk] = []
    for section, words in _group_by_section(blocks):
        start = 0
        while start < len(words):
            window = words[start : start + size]
            chunks.append(
                Chunk(
                    text=" ".join(word for word, _ in window),
                    page=window[0][1],
                    section=section,
                    index=len(chunks),
                )
            )
            if start + size >= len(words):
                break
            start += size - overlap
    return chunks


def _group_by_section(
    blocks: list[Block],
) -> list[tuple[str | None, list[tuple[str, int]]]]:
    groups: list[tuple[str | None, list[tuple[str, int]]]] = []
    for block in blocks:
        if not groups or groups[-1][0] != block.section:
            groups.append((block.section, []))
        groups[-1][1].extend((word, block.page) for word in block.text.split())
    # Very short sections (a stray caption, a two-line heading) carry no useful
    # context alone. Merge them into the section before them.
    merged: list[tuple[str | None, list[tuple[str, int]]]] = []
    for section, words in groups:
        if merged and len(words) < 25 and section != "Abstract":
            merged[-1][1].extend(words)
        else:
            merged.append((section, words))
    return merged
