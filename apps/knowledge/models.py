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
