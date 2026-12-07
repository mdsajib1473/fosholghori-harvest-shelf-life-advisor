"""Enable pgvector, then create SourceDocument and Chunk. The extension step is skipped on SQLite."""

import django.db.models.deletion
import pgvector.django
from django.db import migrations, models
from pgvector.django import VectorExtension


class Migration(migrations.Migration):
    """Initial knowledge tables."""

    initial = True

    dependencies = []

    operations = [
        VectorExtension(),
        migrations.CreateModel(
            name="SourceDocument",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file_name", models.CharField(max_length=200, unique=True)),
                ("title", models.CharField(max_length=300)),
                ("publisher", models.CharField(max_length=200)),
                ("year", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("url", models.URLField(blank=True, max_length=500)),
                ("language", models.CharField(default="en", max_length=10)),
                ("licence_note", models.TextField(blank=True)),
                ("crops", models.CharField(blank=True, help_text="Crop slugs the whole document is about, comma separated", max_length=200)),
                ("page_count", models.PositiveIntegerField(default=0)),
                ("content_hash", models.CharField(blank=True, help_text="SHA-256 of the PDF, to skip unchanged files", max_length=64)),
                ("ingested_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={"ordering": ["title"]},
        ),
        migrations.CreateModel(
            name="Chunk",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("page", models.PositiveIntegerField(help_text="1 based page where the chunk starts")),
                ("position", models.PositiveIntegerField(help_text="Order of the chunk in the document")),
                ("text", models.TextField()),
                ("crop_tags", models.CharField(blank=True, help_text="Comma separated crop keys", max_length=200)),
                ("topic_tags", models.CharField(blank=True, help_text="Comma separated topic keys", max_length=200)),
                ("embedding", pgvector.django.VectorField(blank=True, dimensions=384, null=True)),
                (
                    "document",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chunks", to="knowledge.sourcedocument"),
                ),
            ],
            options={"ordering": ["document", "position"]},
        ),
        migrations.AddConstraint(
            model_name="chunk",
            constraint=models.UniqueConstraint(fields=("document", "position"), name="one_chunk_per_position"),
        ),
    ]
