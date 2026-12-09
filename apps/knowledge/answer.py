"""
Cited advice (ARCHITECTURE sections 7 and 8). Stages, each separate:

normalize -> rate limit -> language -> cache -> (translate if Bangla) ->
retrieve -> not found short circuit (no LLM) -> prompt -> provider chain with
citation, language, chemical and quote validation -> retrieval only if every
provider fails -> AdviceLog.
"""

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from django.conf import settings
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from apps.common import cache_service, throttle
from apps.common.sanitize import clean_text

from .ingest import bangla_ratio, is_chemical, snippet
from .models import AdviceLog, SourceDocument
from .prompts import PROMPT_VERSION, PromptPassage, answer_messages
from .providers.base import AllProvidersFailed, Provider, ProviderError, run_chain
from .retrieval import LEXICAL, Embedder, Passage, RetrievalResult, lexical_search, normalize_question, retrieve
from .translation import translate_to_english

logger = logging.getLogger(__name__)

ANSWERED = AdviceLog.Status.ANSWERED
NOT_FOUND = AdviceLog.Status.NOT_FOUND
RETRIEVAL_ONLY = AdviceLog.Status.RETRIEVAL_ONLY
RATE_LIMITED = AdviceLog.Status.RATE_LIMITED


@dataclass(frozen=True)
class Source:
    """A passage shown to the user: at most SNIPPET_CHARS of text, with title, page and link."""

    pid: str
    title: str
    page: int
    url: str
    snippet: str


@dataclass(frozen=True)
class AdviceResult:
    """What the advice panel shows. `answer` is empty unless status is answered."""

    status: str
    language: str
    answer: str = ""
    sources: list[Source] = field(default_factory=list)
    provider: str = ""
    provider_label: str = ""
    mode: str = ""
    translated: bool = False
    cached: bool = False

    @property
    def answer_html(self) -> str:
        """The answer as escaped HTML, cleaned at display time so older cached answers are fixed too."""
        return answer_html(self.answer)


def detect_language(text: str) -> str:
    """bn when the question is mostly Bengali script, else en."""
    return "bn" if bangla_ratio(text) > 0.3 else "en"


def to_source(pid: str, passage: Passage) -> Source:
    """Display form of a passage: snippet only (rule 15)."""
    return Source(pid, passage.title, passage.page, passage.url, snippet(passage.text, settings.SNIPPET_CHARS))


WORD = re.compile(r"\w+", re.U)


def longest_shared_run(answer: str, source: str) -> int:
    """Longest run of consecutive words the answer copies from the source."""
    a, s = WORD.findall(answer.lower()), WORD.findall(source.lower())
    if not a or not s:
        return 0
    best, previous = 0, [0] * (len(s) + 1)
    for i in range(1, len(a) + 1):
        current = [0] * (len(s) + 1)
        for j in range(1, len(s) + 1):
            if a[i - 1] == s[j - 1]:
                current[j] = previous[j - 1] + 1
                best = max(best, current[j])
        previous = current
    return best


LITERAL_NEWLINE = re.compile(r"\\r\\n|\\n")
BULLET = "- "


def clean_answer(text: str) -> str:
    """
    Turn literal backslash-n sequences from the model into line breaks, then strip
    HTML and control characters line by line, keeping line breaks (bullet lists).
    """
    text = LITERAL_NEWLINE.sub("\n", text)
    lines = [clean_text(line, max_length=2000) for line in text.replace("\r", "").split("\n")]
    return "\n".join(line for line in lines if line)[:2000]


def answer_html(text: str) -> str:
    """Paragraphs, with runs of lines starting with "- " as a bulleted list; every piece of text is escaped."""
    parts, bullets = [], []
    for line in clean_answer(text).split("\n"):
        if line.startswith(BULLET):
            bullets.append(format_html("<li>{}</li>", line[len(BULLET) :].strip()))
            continue
        if bullets:
            parts.append(format_html('<ul class="list-disc space-y-1 pl-5">{}</ul>', mark_safe("".join(bullets))))
            bullets = []
        if line:
            parts.append(format_html("<p>{}</p>", line))
    if bullets:
        parts.append(format_html('<ul class="list-disc space-y-1 pl-5">{}</ul>', mark_safe("".join(bullets))))
    return mark_safe("".join(parts))


def make_validator(language: str, prompt_passages: Sequence[PromptPassage]):
    """Reply checks; a failure is a provider failure, so the chain tries the next provider."""
    by_id = {p.pid: p for p in prompt_passages}

    def validate(reply: dict) -> dict:
        """Citations, language, no chemical advice, no long quotes from paraphrase only sources."""
        answer = reply.get("answer")
        citations = reply.get("citations")
        if not isinstance(answer, str) or not isinstance(citations, list) or not all(isinstance(c, str) for c in citations):
            raise ProviderError("reply does not have the answer and citations fields")
        answer = clean_answer(answer)
        citations = list(dict.fromkeys(c.strip() for c in citations))
        if not answer and not citations:
            return {"answer": "", "citations": []}  # the model says the passages do not answer it
        if not citations:
            raise ProviderError("answer cites no supplied passage")
        unknown = [c for c in citations if c not in by_id]
        if unknown:
            raise ProviderError(f"answer cites unknown ids {unknown}")
        if not answer:
            raise ProviderError("citations without an answer")
        ratio = bangla_ratio(answer)
        if (language == "bn" and ratio < 0.6) or (language == "en" and ratio > 0.05):
            raise ProviderError("answer is not in the question's language")
        if is_chemical(answer, settings.CHEMICAL_EXCLUDE_KEYWORDS):
            raise ProviderError("answer contains chemical treatment advice")
        for cid in citations:
            p = by_id[cid]
            if p.paraphrase_only and longest_shared_run(answer, p.text) > settings.PARAPHRASE_MAX_QUOTE_WORDS:
                raise ProviderError("answer quotes a paraphrase only source at length")
        return {"answer": answer, "citations": citations}

    return validate


def find_passages(question: str, language: str, crop: str | None, embedder: Embedder | None) -> tuple[RetrievalResult, bool]:
    """
    English questions search directly. Bangla questions are translated first;
    if translation fails everywhere, the lexical search runs on the Bangla text.
    Returns the result and whether a translation was used.
    """
    if language == "bn":
        english = translate_to_english(question)
        if english is None:
            passages = lexical_search(question, crop)
            return RetrievalResult(passages=passages, mode=LEXICAL, found=bool(passages)), False
        return retrieve(english, crop, embedder), True
    return retrieve(question, crop, embedder), False


def log(user, lot, question: str, result: AdviceResult, retrieved: Sequence[Passage], cited_ids: Sequence[int]) -> None:
    """Write the AdviceLog row for this decision."""
    AdviceLog.objects.create(
        user=user if getattr(user, "pk", None) else None,
        lot=lot,
        question=question,
        language=result.language,
        retrieved_chunk_ids=",".join(str(p.chunk_id) for p in retrieved),
        cited_chunk_ids=",".join(str(c) for c in cited_ids),
        retrieval_mode=result.mode,
        translated=result.translated,
        provider="cache" if result.cached else result.provider_label[:40],
        status=result.status,
    )


def advise(
    question: str,
    crop: str | None,
    user=None,
    lot=None,
    embedder: Embedder | None = None,
    providers: Sequence[Provider] | None = None,
) -> AdviceResult:
    """Answer a handling question from the indexed documents, or say it is not found."""
    question = normalize_question(clean_text(question, max_length=settings.QUESTION_MAX_CHARS))
    language = detect_language(question)
    if user is not None and getattr(user, "pk", None) and not throttle.hit("advice", user.pk, settings.RATE_LIMIT_ADVICE_PER_HOUR):
        result = AdviceResult(status=RATE_LIMITED, language=language)
        log(user, lot, question, result, [], [])
        return result

    cache_parts = [PROMPT_VERSION, crop or "", question, language]
    cached = cache_service.get_cached("advice", cache_parts)
    if cached is not None:
        result = AdviceResult(**{**cached, "cached": True, "sources": [Source(**s) for s in cached["sources"]]})
        log(user, lot, question, result, [], [])
        return result

    retrieval, translated = find_passages(question, language, crop, embedder)
    passages = retrieval.passages
    if not retrieval.found:
        result = AdviceResult(status=NOT_FOUND, language=language, mode=retrieval.mode, translated=translated)
        log(user, lot, question, result, passages, [])
        cache_service.set_cached("advice", cache_parts, settings.ADVICE_CACHE_TTL, _to_cache(result))
        return result

    paraphrase = set(
        SourceDocument.objects.filter(
            file_name__in={p.file_name for p in passages}, licence_note=settings.PARAPHRASE_ONLY_LICENCE_NOTE
        ).values_list("file_name", flat=True)
    )
    prompt_passages = [PromptPassage(f"P{i}", p.title, p.page, p.text, p.file_name in paraphrase) for i, p in enumerate(passages, 1)]
    ids = {pp.pid: p for pp, p in zip(prompt_passages, passages)}
    try:
        reply, provider = run_chain(
            answer_messages(question, language, crop, prompt_passages), language, make_validator(language, prompt_passages), providers
        )
    except AllProvidersFailed:
        result = AdviceResult(
            status=RETRIEVAL_ONLY,
            language=language,
            sources=[to_source(pid, p) for pid, p in ids.items()],
            mode=retrieval.mode,
            translated=translated,
        )
        log(user, lot, question, result, passages, [])
        return result

    if not reply["answer"]:
        result = AdviceResult(
            status=NOT_FOUND, language=language, provider=provider.name, provider_label=provider.label, mode=retrieval.mode, translated=translated
        )
        log(user, lot, question, result, passages, [])
        cache_service.set_cached("advice", cache_parts, settings.ADVICE_CACHE_TTL, _to_cache(result))
        return result

    cited = [ids[c] for c in reply["citations"]]
    result = AdviceResult(
        status=ANSWERED,
        language=language,
        answer=reply["answer"],
        sources=[to_source(c, ids[c]) for c in reply["citations"]],
        provider=provider.name,
        provider_label=provider.label,
        mode=retrieval.mode,
        translated=translated,
    )
    log(user, lot, question, result, passages, [p.chunk_id for p in cited])
    cache_service.set_cached("advice", cache_parts, settings.ADVICE_CACHE_TTL, _to_cache(result))
    return result


def _to_cache(result: AdviceResult) -> dict:
    """Plain dict for the cache (sources as dicts)."""
    return {
        "status": result.status,
        "language": result.language,
        "answer": result.answer,
        "sources": [s.__dict__ for s in result.sources],
        "provider": result.provider,
        "provider_label": result.provider_label,
        "mode": result.mode,
        "translated": result.translated,
    }

