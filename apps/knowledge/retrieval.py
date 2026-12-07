"""
Retrieval (ARCHITECTURE sections 7 and 8).

Semantic: embed the question with the "query: " prefix, cosine search over
chunks for the crop plus general chunks, top k, then a threshold from
settings decides whether anything was found. Lexical fallback: Postgres full
text rank over the same filter, with a small bilingual topic keyword map so
Bangla questions find English passages.
"""

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from django.conf import settings
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db.models import Q, QuerySet

from apps.common import cache_service

from .ingest import keyword_pattern
from .models import Chunk

logger = logging.getLogger(__name__)

SEMANTIC = "semantic"
LEXICAL = "lexical"
QUERY_EMBED_TTL = 30 * 24 * 60 * 60


class EmbedderUnavailable(Exception):
    """The embedder cannot run (missing library, Space down). Retrieval falls back to lexical."""


class Embedder(Protocol):
    """Turns texts into 384 dimension unit vectors. mode is "query" or "passage" (the e5 prefixes)."""

    name: str

    def embed(self, texts: Sequence[str], mode: str) -> list[list[float]]:
        """Embed texts with the e5 prefix for the mode."""


class LocalEmbedder:
    """
    sentence-transformers on this machine. Development and offline ingestion
    only: the library is in requirements-ingest.txt, never on Render.
    """

    def __init__(self, model_name: str | None = None) -> None:
        """Remember the model; it is loaded on first use."""
        self.name = model_name or settings.EMBEDDING_MODEL

    @staticmethod
    @lru_cache(maxsize=1)
    def _model(name: str):
        """Load the model once per process."""
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbedderUnavailable("sentence-transformers is not installed") from exc
        return SentenceTransformer(name, device="cpu")

    def embed(self, texts: Sequence[str], mode: str) -> list[list[float]]:
        """Embed with "query: " or "passage: " and unit length, so dot product is cosine."""
        if mode not in ("query", "passage"):
            raise ValueError("mode must be query or passage")
        prefixed = [f"{mode}: {t}" for t in texts]
        vectors = self._model(self.name).encode(prefixed, normalize_embeddings=True, batch_size=32, show_progress_bar=False)
        return [v.tolist() for v in vectors]


class SpaceEmbedder:
    """The Space /embed endpoint (CPU on the Space, no ZeroGPU quota). Used in production."""

    def __init__(self, model_name: str | None = None) -> None:
        """The Space runs the same e5 model as ingest; the name keys the cache."""
        self.name = model_name or settings.EMBEDDING_MODEL

    def embed(self, texts: Sequence[str], mode: str) -> list[list[float]]:
        """One call per text; any Space failure becomes EmbedderUnavailable (lexical fallback)."""
        from .providers.base import ProviderError
        from .providers.space import call_space

        vectors = []
        for text in texts:
            try:
                vector = call_space("/embed", text, mode)
            except ProviderError as exc:
                raise EmbedderUnavailable(str(exc)) from exc
            if not isinstance(vector, list) or len(vector) != 384:
                raise EmbedderUnavailable("Space /embed returned an unexpected vector")
            vectors.append([float(x) for x in vector])
        return vectors


def default_embedder() -> Embedder:
    """The Space in production (EMBEDDER=space), sentence-transformers locally (EMBEDDER=local)."""
    return SpaceEmbedder() if settings.EMBEDDER == "space" else LocalEmbedder()


@dataclass(frozen=True)
class Passage:
    """A retrieved chunk with its document, page, link and score."""

    chunk_id: int
    title: str
    page: int
    url: str
    text: str
    score: float
    file_name: str


@dataclass(frozen=True)
class RetrievalResult:
    """Up to k passages, the mode used, and whether the best one clears the threshold."""

    passages: list[Passage]
    mode: str
    found: bool

    @property
    def best_score(self) -> float:
        """Score of the top passage, or 0."""
        return self.passages[0].score if self.passages else 0.0


def normalize_question(question: str) -> str:
    """Trim and collapse whitespace."""
    return " ".join(question.split())


def crop_filter(queryset: QuerySet, crop: str | None) -> QuerySet:
    """Chunks tagged with the crop, plus general chunks with no crop tag. No crop: everything."""
    if not crop:
        return queryset
    return queryset.filter(Q(crop_tags="") | Q(crop_tags__regex=rf"(^|,){re.escape(crop)}(,|$)"))


def to_passage(chunk: Chunk, score: float) -> Passage:
    """Passage from a chunk with its document loaded."""
    doc = chunk.document
    return Passage(chunk.id, doc.title, chunk.page, doc.url, chunk.text, float(score), doc.file_name)


def embed_query(question: str, embedder: Embedder) -> list[float]:
    """Query embedding through the cache service (30 days)."""
    return cache_service.get_or_compute(
        "embed", [embedder.name, question], QUERY_EMBED_TTL, lambda: embedder.embed([question], "query")[0]
    )


def semantic_search(question: str, crop: str | None, embedder: Embedder, k: int | None = None) -> list[Passage]:
    """Top k chunks by cosine similarity (1 minus pgvector cosine distance)."""
    from pgvector.django import CosineDistance

    k = k or settings.RETRIEVAL_TOP_K
    vector = embed_query(normalize_question(question), embedder)
    chunks = (
        crop_filter(Chunk.objects.exclude(embedding=None), crop)
        .select_related("document")
        .annotate(distance=CosineDistance("embedding", vector))
        .order_by("distance")[:k]
    )
    return [to_passage(c, 1 - c.distance) for c in chunks]


ENGLISH_WORD = re.compile(r"[A-Za-z]{3,}")
STOP_WORDS = {"the", "and", "for", "how", "what", "can", "should", "with", "does", "are", "when", "which", "from", "this", "that", "into", "keep", "much"}


def lexical_terms(question: str) -> list[str]:
    """English search words: the question's own English words plus English keywords of every topic it mentions."""
    terms = [w.lower() for w in ENGLISH_WORD.findall(question) if w.lower() not in STOP_WORDS]
    lowered = question.lower()
    for words in settings.TOPIC_KEYWORDS.values():
        if any(keyword_pattern(w).search(lowered) for w in words):
            terms.extend(w for w in words if w.isascii() and " " not in w)
    for crop, words in settings.CROP_KEYWORDS.items():
        if any(keyword_pattern(w).search(lowered) for w in words):
            terms.append(crop)
    return list(dict.fromkeys(terms))


def lexical_search(question: str, crop: str | None, k: int | None = None) -> list[Passage]:
    """Postgres full text rank (English config) over the crop filter, any of the terms."""
    k = k or settings.RETRIEVAL_TOP_K
    terms = lexical_terms(question)
    if not terms:
        return []
    query = SearchQuery(terms[0], config="english")
    for term in terms[1:]:
        query |= SearchQuery(term, config="english")
    chunks = (
        crop_filter(Chunk.objects.all(), crop)
        .select_related("document")
        .annotate(rank=SearchRank(SearchVector("text", config="english"), query))
        .filter(rank__gt=0)
        .order_by("-rank")[:k]
    )
    return [to_passage(c, c.rank) for c in chunks]


def retrieve(question: str, crop: str | None, embedder: Embedder | None = None) -> RetrievalResult:
    """
    Semantic search, judged against RETRIEVAL_THRESHOLD. If the embedder is
    unavailable, lexical search (found when anything matches).
    """
    try:
        passages = semantic_search(question, crop, embedder or default_embedder())
    except EmbedderUnavailable as exc:
        logger.warning("Embedder unavailable, lexical fallback: %s", exc)
        passages = lexical_search(question, crop)
        return RetrievalResult(passages=passages, mode=LEXICAL, found=bool(passages))
    found = bool(passages) and passages[0].score >= settings.RETRIEVAL_THRESHOLD
    return RetrievalResult(passages=passages, mode=SEMANTIC, found=found)
