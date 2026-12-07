"""Source documents and their embedded text chunks (pgvector)."""

from django.db import models
from pgvector.django import VectorField

EMBEDDING_DIMENSIONS = 384


class SourceDocument(models.Model):
    """A PDF listed in data/sources.csv. The file itself is never committed."""

    file_name = models.CharField(max_length=200, unique=True)
    title = models.CharField(max_length=300)
    publisher = models.CharField(max_length=200)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    url = models.URLField(max_length=500, blank=True)
    language = models.CharField(max_length=10, default="en")
    licence_note = models.TextField(blank=True)
    crops = models.CharField(max_length=200, blank=True, help_text="Crop slugs the whole document is about, comma separated")
    page_count = models.PositiveIntegerField(default=0)
    content_hash = models.CharField(max_length=64, blank=True, help_text="SHA-256 of the PDF, to skip unchanged files")
    ingested_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["title"]

    def __str__(self) -> str:
        """Title, used by the admin."""
        return self.title


class Chunk(models.Model):
    """About 350 words of one document, with page, tags and a 384 dimension e5 embedding."""

    document = models.ForeignKey(SourceDocument, on_delete=models.CASCADE, related_name="chunks")
    page = models.PositiveIntegerField(help_text="1 based page where the chunk starts")
    position = models.PositiveIntegerField(help_text="Order of the chunk in the document")
    text = models.TextField()
    crop_tags = models.CharField(max_length=200, blank=True, help_text="Comma separated crop keys")
    topic_tags = models.CharField(max_length=200, blank=True, help_text="Comma separated topic keys")
    embedding = VectorField(dimensions=EMBEDDING_DIMENSIONS, null=True, blank=True)

    class Meta:
        ordering = ["document", "position"]
        constraints = [models.UniqueConstraint(fields=["document", "position"], name="one_chunk_per_position")]

    def __str__(self) -> str:
        """Document and page, used by the admin."""
        return f"{self.document} p.{self.page} #{self.position}"


class AdviceLog(models.Model):
    """One advice decision (rule 27). No prompts, tokens or phone numbers are stored."""

    class Status(models.TextChoices):
        ANSWERED = "answered", "Answered"
        NOT_FOUND = "not_found", "Not found in the sources"
        RETRIEVAL_ONLY = "retrieval_only", "Retrieval only"
        RATE_LIMITED = "rate_limited", "Rate limited"

    user = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="advice_logs")
    lot = models.ForeignKey("lots.Lot", on_delete=models.SET_NULL, null=True, blank=True, related_name="advice_logs")
    question = models.TextField()
    language = models.CharField(max_length=5)
    retrieved_chunk_ids = models.CharField(max_length=200, blank=True)
    cited_chunk_ids = models.CharField(max_length=200, blank=True)
    retrieval_mode = models.CharField(max_length=20, blank=True)
    translated = models.BooleanField(default=False)
    provider = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        """Status and time, used by the admin."""
        return f"{self.status} {self.created_at:%Y-%m-%d %H:%M}"
