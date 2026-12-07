"""
Evaluate retrieval on data/eval/questions.csv (needs Postgres with the ingested chunks).

Per language: hit rate at 4 (an expected file and page among the top 4) for
answerable questions, false answer rate (best score clears the threshold)
for unanswerable ones, and a recommended threshold.
"""

import csv
from collections import defaultdict
from dataclasses import dataclass

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.knowledge.retrieval import LocalEmbedder, semantic_search

COLUMNS = ("id", "language", "question", "crop", "answerable", "expected_file", "expected_pages")


@dataclass(frozen=True)
class Outcome:
    """One question's result: best score and whether an expected passage is in the top 4."""

    qid: str
    language: str
    answerable: bool
    best: float
    hit: bool


def is_hit(passages, expected_file: str, expected_pages: list[int]) -> bool:
    """A passage from the expected file whose chunk starts on the expected page or the page before."""
    for p in passages:
        if p.file_name.startswith(expected_file) and any(page - 1 <= p.page <= page for page in expected_pages):
            return True
    return False


def rates(outcomes: list[Outcome], threshold: float) -> dict:
    """Hit rate at 4, answered and correct rate, and false answer rate at one threshold."""
    answerable = [o for o in outcomes if o.answerable]
    unanswerable = [o for o in outcomes if not o.answerable]
    return {
        "n_answerable": len(answerable),
        "n_unanswerable": len(unanswerable),
        "hit_at_4": sum(o.hit for o in answerable) / len(answerable) if answerable else 0.0,
        "answered_correct": sum(o.hit and o.best >= threshold for o in answerable) / len(answerable) if answerable else 0.0,
        "false_answer": sum(o.best >= threshold for o in unanswerable) / len(unanswerable) if unanswerable else 0.0,
    }


def recommend_threshold(outcomes: list[Outcome]) -> float:
    """Threshold that maximizes answered correct minus false answers; ties go to the higher threshold."""
    best_t, best_value = 0.0, -2.0
    for step in range(60, 100):
        t = step / 100
        r = rates(outcomes, t)
        value = r["answered_correct"] - r["false_answer"]
        if value >= best_value:
            best_t, best_value = t, value
    return best_t


class Command(BaseCommand):
    """Run every question through semantic search and print the report."""

    help = "Report hit rate at 4 and false answer rate per language, and recommend RETRIEVAL_THRESHOLD."

    def handle(self, *args, **options) -> None:
        """Load questions, search, report."""
        with open(settings.EVAL_QUESTIONS_CSV, encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        embedder = LocalEmbedder()
        outcomes = []
        for row in rows:
            passages = semantic_search(row["question"], row["crop"] or None, embedder)
            answerable = row["answerable"].strip().lower() == "yes"
            pages = [int(p) for p in row["expected_pages"].split(";") if p.strip()]
            hit = answerable and is_hit(passages, row["expected_file"], pages)
            best = passages[0].score if passages else 0.0
            outcomes.append(Outcome(row["id"], row["language"], answerable, best, hit))
            top = ", ".join(f"{p.file_name[:12]} p{p.page} {p.score:.3f}" for p in passages)
            self.stdout.write(f"{row['id']:>4} {row['language']} {'A' if answerable else 'U'} best={best:.3f} hit={hit!s:5} | {top}")

        current = settings.RETRIEVAL_THRESHOLD
        recommended = recommend_threshold(outcomes)
        by_language = defaultdict(list)
        for o in outcomes:
            by_language[o.language].append(o)
        self.stdout.write("")
        for label, group in [*sorted(by_language.items()), ("all", outcomes)]:
            for name, t in (("current", current), ("recommended", recommended)):
                r = rates(group, t)
                self.stdout.write(
                    f"{label:>3} {name:>11} t={t:.2f}: answerable={r['n_answerable']} hit@4={r['hit_at_4']:.0%} "
                    f"answered_correct={r['answered_correct']:.0%} | unanswerable={r['n_unanswerable']} false_answer={r['false_answer']:.0%}"
                )
        self.stdout.write(self.style.SUCCESS(f"Recommended RETRIEVAL_THRESHOLD={recommended:.2f} (current {current:.2f})"))
