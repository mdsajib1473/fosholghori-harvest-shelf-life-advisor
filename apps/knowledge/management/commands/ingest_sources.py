"""
Ingest the PDFs listed in data/sources.csv into Neon (offline, owner PC only).

Extract per page, drop garbled Bangla pages, chunk, drop chunks with contact
details or chemical treatment content, tag crops and topics, embed with the
"passage: " prefix and replace that document's chunks. Rerunnable: unchanged
files are skipped and a changed file's chunks are replaced, never duplicated.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.knowledge import ingest
from apps.knowledge.models import Chunk, SourceDocument
from apps.knowledge.retrieval import LocalEmbedder

EMBED_BATCH = 32


class Command(BaseCommand):
    """Read, chunk, filter, tag, embed and store every source document."""

    help = "Ingest data/sources/*.pdf listed in data/sources.csv. Use --dry-run to only count."

    def add_arguments(self, parser) -> None:
        """--dry-run, --force and --file."""
        parser.add_argument("--dry-run", action="store_true", help="Extract and count only; no embedding, no database writes")
        parser.add_argument("--force", action="store_true", help="Re-ingest files whose content did not change")
        parser.add_argument("--file", help="Only this file_name from sources.csv")

    def handle(self, *args, dry_run: bool = False, force: bool = False, file: str | None = None, **options) -> None:
        """Process each row and print one summary line per file."""
        rows = ingest.read_sources(settings.SOURCES_CSV)
        if file:
            rows = [r for r in rows if r.file_name == file]
            if not rows:
                raise CommandError(f"{file} is not in sources.csv")
        embedder = None if dry_run else LocalEmbedder()
        for row in rows:
            self.ingest_row(row, embedder, dry_run, force)

    def ingest_row(self, row: ingest.SourceRow, embedder, dry_run: bool, force: bool) -> None:
        """One document: extract, filter, chunk, embed, write."""
        path = settings.SOURCES_DIR / row.file_name
        if not path.is_file():
            self.stderr.write(f"MISSING {row.file_name}")
            return
        digest = ingest.file_hash(path)
        existing = None if dry_run else SourceDocument.objects.filter(file_name=row.file_name).first()
        if existing and existing.content_hash == digest and existing.chunks.exists() and not force:
            self.stdout.write(f"UNCHANGED {row.file_name}: {existing.chunks.count()} chunks kept")
            return

        pages = ingest.extract_pages(path)
        garbled = [n for n, text in enumerate(pages, 1) if ingest.is_bangla_page(text) and ingest.looks_garbled_bangla(text)]
        usable = ["" if n in garbled else text for n, text in enumerate(pages, 1)]
        if not any(t.strip() for t in usable):
            self.stderr.write(f"SKIPPED {row.file_name}: no usable text ({len(garbled)} garbled Bangla pages)")
            return

        drafts = ingest.chunk_pages(usable, settings.CHUNK_WORDS, settings.CHUNK_OVERLAP_WORDS)
        contact = [d for d in drafts if ingest.has_contact_details(d.text)]
        chemical, cleaned, kept = [], 0, []
        for draft in drafts:
            if draft in contact:
                continue
            text, share = ingest.remove_chemical_sentences(draft.text, settings.CHEMICAL_EXCLUDE_KEYWORDS)
            if share > settings.CHEMICAL_MAX_SHARE or len(text.split()) < settings.CHUNK_MIN_WORDS:
                chemical.append(draft)
                continue
            if share > 0:
                cleaned += 1
                draft = ingest.ChunkDraft(page=draft.page, position=draft.position, text=text)
            kept.append(draft)
        doc_crops = [c.strip() for c in row.crops.split(",") if c.strip()]
        paraphrase_only = row.licence_note == settings.PARAPHRASE_ONLY_LICENCE_NOTE
        summary = (
            f"{row.file_name}: pages={len(pages)} garbled_bangla_pages={len(garbled)} chunks={len(drafts)} "
            f"dropped_contact={len(contact)} dropped_chemical={len(chemical)} chemical_sentences_removed_in={cleaned} "
            f"kept={len(kept)} paraphrase_only={paraphrase_only}"
        )
        if dry_run:
            self.stdout.write(f"DRY RUN {summary}")
            if garbled:
                self.stdout.write(f"  garbled Bangla pages: {garbled}")
            return

        vectors = []
        for start in range(0, len(kept), EMBED_BATCH):
            vectors.extend(embedder.embed([d.text for d in kept[start : start + EMBED_BATCH]], "passage"))

        chunks = []
        for draft, vector in zip(kept, vectors):
            crops = list(dict.fromkeys(doc_crops + ingest.matching_keys(draft.text, settings.CROP_KEYWORDS)))
            topics = ingest.matching_keys(draft.text, settings.TOPIC_KEYWORDS)
            chunks.append(
                Chunk(page=draft.page, position=draft.position, text=draft.text, crop_tags=",".join(crops), topic_tags=",".join(topics), embedding=vector)
            )

        with transaction.atomic():
            doc, _ = SourceDocument.objects.update_or_create(
                file_name=row.file_name,
                defaults={
                    "title": row.title,
                    "publisher": row.publisher,
                    "year": row.year,
                    "url": row.url,
                    "language": row.language,
                    "licence_note": row.licence_note,
                    "crops": row.crops,
                    "page_count": len(pages),
                    "content_hash": digest,
                    "ingested_at": timezone.now(),
                },
            )
            doc.chunks.all().delete()
            for chunk in chunks:
                chunk.document = doc
            Chunk.objects.bulk_create(chunks, batch_size=200)
        self.stdout.write(self.style.SUCCESS(f"INGESTED {summary}"))
