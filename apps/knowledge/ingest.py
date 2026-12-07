"""
Ingestion stages, each testable on its own: read the sources list, extract
text per page, chunk, tag, exclude chemical treatment and personal contact
passages, and check Bangla text for legacy font garbling. Embedding and
writing live in the ingest_sources command.
"""

import csv
import hashlib
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

SOURCE_COLUMNS = ("file_name", "title", "publisher", "year", "language", "url", "licence_note", "crops")


@dataclass(frozen=True)
class SourceRow:
    """One row of data/sources.csv."""

    file_name: str
    title: str
    publisher: str
    year: int | None
    language: str
    url: str
    licence_note: str
    crops: str


@dataclass(frozen=True)
class ChunkDraft:
    """A chunk before tagging and embedding: start page (1 based), order and text."""

    page: int
    position: int
    text: str


def read_sources(path: Path) -> list[SourceRow]:
    """Rows of the sources CSV. Raises ValueError if a column is missing."""
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = set(SOURCE_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"sources.csv is missing columns: {sorted(missing)}")
        rows = []
        for raw in reader:
            year = raw["year"].strip()
            rows.append(
                SourceRow(
                    file_name=raw["file_name"].strip(),
                    title=raw["title"].strip(),
                    publisher=raw["publisher"].strip(),
                    year=int(year) if year.isdigit() else None,
                    language=raw["language"].strip() or "en",
                    url=raw["url"].strip(),
                    licence_note=raw["licence_note"].strip(),
                    crops=raw["crops"].strip(),
                )
            )
        return rows


def file_hash(path: Path) -> str:
    """SHA-256 of a file, to skip documents that did not change."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_pages(path: Path) -> list[str]:
    """Text of each page with pypdf (BSD licence). Empty string for image only pages."""
    import logging

    from pypdf import PdfReader

    logging.getLogger("pypdf").setLevel(logging.ERROR)
    return [(page.extract_text() or "") for page in PdfReader(str(path)).pages]


def clean_text(text: str) -> str:
    """Join hyphenated line breaks and collapse whitespace."""
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    return re.sub(r"\s+", " ", text).strip()


def chunk_pages(pages: Sequence[str], size: int, overlap: int) -> list[ChunkDraft]:
    """
    Split the document into windows of `size` words that overlap by `overlap`
    words. Each chunk keeps the page its first word came from.
    """
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    words: list[tuple[str, int]] = []
    for number, page in enumerate(pages, start=1):
        words.extend((word, number) for word in clean_text(page).split())
    chunks = []
    step = size - overlap
    start = 0
    while start < len(words):
        window = words[start : start + size]
        chunks.append(ChunkDraft(page=window[0][1], position=len(chunks), text=" ".join(w for w, _ in window)))
        if start + size >= len(words):
            break
        start += step
    return chunks


def keyword_pattern(keyword: str) -> re.Pattern:
    """English keywords match at a word start (so 'fumigat' finds 'fumigation'); Bangla matches anywhere."""
    escaped = re.escape(keyword.lower())
    return re.compile(rf"\b{escaped}" if keyword.isascii() else escaped)


def matching_keys(text: str, keywords: dict[str, Iterable[str]]) -> list[str]:
    """Keys whose keywords appear in the text, in the order of the dict."""
    lowered = text.lower()
    return [key for key, words in keywords.items() if any(keyword_pattern(w).search(lowered) for w in words)]


def is_chemical(text: str, keywords: Iterable[str]) -> bool:
    """True if the text mentions any chemical treatment keyword."""
    lowered = text.lower()
    return any(keyword_pattern(w).search(lowered) for w in keywords)


SENTENCE_BREAK = re.compile(r"(?<=[.!?।])\s+|\s*[✦•●]\s*")


def remove_chemical_sentences(text: str, keywords: Iterable[str]) -> tuple[str, float]:
    """
    Drop the sentences (and bullet items) that mention a chemical treatment.

    Returns the cleaned text and the share of words removed, so the caller can
    drop a chunk that is mostly about chemical treatment (rule 18).
    """
    parts = [p for p in SENTENCE_BREAK.split(text) if p and p.strip()]
    kept = [p for p in parts if not is_chemical(p, keywords)]
    total = sum(len(p.split()) for p in parts) or 1
    removed = total - sum(len(p.split()) for p in kept)
    return " ".join(p.strip() for p in kept), removed / total


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
BD_PHONE = re.compile(r"(?:\+?88[\s-]?)?\b01[3-9]\d{2}[\s-]?\d{6}\b")


def has_contact_details(text: str) -> bool:
    """True if the text holds an e-mail address or a Bangladeshi mobile number (never stored)."""
    return bool(EMAIL.search(text) or BD_PHONE.search(text))


def snippet(text: str, limit: int) -> str:
    """At most `limit` characters, cut at a word boundary."""
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut if cut else text[:limit]


def bangla_ratio(text: str) -> float:
    """Share of letters that are in the Bengali Unicode block."""
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for ch in letters if "ঀ" <= ch <= "৿") / len(letters)


# Characters that SutonnyMJ style legacy fonts leave behind when extracted as Latin text.
LEGACY_MARKERS = set("‡†¨©ˆ¯¦Ö¶")


# Vowel signs, hasanta and other marks that can never start a correct Bangla word.
BANGLA_MARKS = re.compile(r"[ঁ-ঃ়া-্ৗ]")
BANGLA_WORD = re.compile(r"[ঀ-৿‌‍]+")


def broken_bangla_share(text: str) -> float:
    """Share of Bangla words that begin with a combining mark (a sign of a broken font mapping)."""
    words = BANGLA_WORD.findall(text)
    if not words:
        return 0.0
    return sum(1 for w in words if BANGLA_MARKS.match(w)) / len(words)


def is_bangla_page(text: str) -> bool:
    """A page that is mostly Bengali script."""
    return bangla_ratio(text) > 0.2


def looks_garbled_bangla(text: str) -> bool:
    """
    Bangla text that is not readable Unicode Bangla.

    Two failure kinds: legacy (SutonnyMJ style) fonts extract as Latin letters
    with symbols such as the dagger; fonts with a broken Unicode map extract
    as Bengali characters in the wrong order, so many words start with a
    vowel sign or hasanta.
    """
    if not text.strip():
        return True
    markers = sum(1 for ch in text if ch in LEGACY_MARKERS)
    if markers > len(text) * 0.01:
        return True
    return broken_bangla_share(text) > 0.02
