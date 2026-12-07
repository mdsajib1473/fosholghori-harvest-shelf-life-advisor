"""Knowledge tests. Pure stages run everywhere; pgvector and full text tests need Postgres and are skipped on SQLite."""

import unittest

from django.conf import settings
from django.db import connection
from django.test import SimpleTestCase, TestCase

from apps.knowledge import ingest, retrieval
from apps.knowledge.models import Chunk, SourceDocument

needs_postgres = unittest.skipUnless(connection.vendor == "postgresql", "needs Postgres with pgvector")


class SourcesCsvTests(SimpleTestCase):
    def test_columns_and_rows(self):
        rows = ingest.read_sources(settings.SOURCES_CSV)
        self.assertEqual(len(rows), 8)
        for row in rows:
            self.assertTrue(row.title and row.publisher and row.licence_note, row.file_name)
            self.assertTrue(row.file_name.endswith(".pdf"))

    def test_unstated_licences_use_the_snippet_note(self):
        unstated = sorted(r.file_name[:5] for r in ingest.read_sources(settings.SOURCES_CSV) if r.licence_note == settings.PARAPHRASE_ONLY_LICENCE_NOTE)
        self.assertEqual(unstated, ["BARI ", "HANDL", "Papay", "Post "])


class ChunkingTests(SimpleTestCase):
    def test_size_overlap_and_pages(self):
        pages = [" ".join(f"a{i}" for i in range(300)), " ".join(f"b{i}" for i in range(300))]
        chunks = ingest.chunk_pages(pages, size=350, overlap=60)
        self.assertEqual([c.position for c in chunks], [0, 1])
        self.assertEqual(len(chunks[0].text.split()), 350)
        self.assertEqual(chunks[0].page, 1)
        self.assertEqual(chunks[1].page, 1)  # starts at word 290, still on page 1
        self.assertEqual(chunks[0].text.split()[-60:], chunks[1].text.split()[:60])
        self.assertTrue(chunks[1].text.endswith("b299"))

    def test_bad_overlap(self):
        with self.assertRaises(ValueError):
            ingest.chunk_pages(["x"], size=10, overlap=10)

    def test_empty_document(self):
        self.assertEqual(ingest.chunk_pages(["", "  "], 350, 60), [])

    def test_hyphenation_joined(self):
        self.assertEqual(ingest.clean_text("tem-\nperature  is\nhigh"), "temperature is high")


class FilterAndTagTests(SimpleTestCase):
    def test_crop_and_topic_tags_both_languages(self):
        self.assertEqual(ingest.matching_keys("Store ripe tomatoes in shade", settings.CROP_KEYWORDS), ["tomato"])
        self.assertIn("storage", ingest.matching_keys("টমেটো কীভাবে সংরক্ষণ করব", settings.TOPIC_KEYWORDS))
        self.assertIn("cooling", ingest.matching_keys("Pre-cooling removes field heat", settings.TOPIC_KEYWORDS))

    def test_chemical_exclusion(self):
        words = settings.CHEMICAL_EXCLUDE_KEYWORDS
        self.assertTrue(ingest.is_chemical("Dip in 150 ppm chlorine solution", words))
        self.assertTrue(ingest.is_chemical("Fumigation with sulphur", words))
        self.assertTrue(ingest.is_chemical("কার্বাইড দিয়ে পাকানো", words))
        self.assertFalse(ingest.is_chemical("Keep the crates in shade and handle gently", words))

    def test_chemical_sentences_removed_not_whole_chunk(self):
        text = "Plastic crates are highly recommended for tomatoes. ✦ Sanitizer such as sodium hypochlorite reduces microbial load. Handle crates with care."
        cleaned, share = ingest.remove_chemical_sentences(text, settings.CHEMICAL_EXCLUDE_KEYWORDS)
        self.assertIn("Plastic crates are highly recommended", cleaned)
        self.assertIn("Handle crates with care", cleaned)
        self.assertNotIn("hypochlorite", cleaned)
        self.assertGreater(share, 0)

    def test_dose_wash_is_chemical(self):
        sentence = "Washed in clean water mixed with calcinated calcium powder at the rate of 0.1% for 5 minutes."
        self.assertTrue(ingest.is_chemical(sentence, settings.CHEMICAL_EXCLUDE_KEYWORDS))

    def test_contact_details(self):
        self.assertTrue(ingest.has_contact_details("Email: someone@example.org"))
        self.assertTrue(ingest.has_contact_details("Cell: 01712345678"))
        self.assertTrue(ingest.has_contact_details("Phone +88-01712 345678"))
        self.assertFalse(ingest.has_contact_details("Store at 12 to 15 C for 14 days, 90 percent humidity"))

    def test_snippet(self):
        text = "word " * 100
        cut = ingest.snippet(text.strip(), 300)
        self.assertLessEqual(len(cut), 300)
        self.assertFalse(cut.endswith(" "))
        self.assertEqual(ingest.snippet("short", 300), "short")


class BanglaCheckTests(SimpleTestCase):
    def test_clean_unicode_bangla(self):
        text = "বাংলাদেশ কৃষি গবেষণা ইনস্টিটিউট। টমেটো ছায়ায় রাখুন এবং সাবধানে নাড়াচাড়া করুন।"
        self.assertTrue(ingest.is_bangla_page(text))
        self.assertFalse(ingest.looks_garbled_bangla(text))

    def test_broken_unicode_map(self):
        # Shape of the BARC manual's Bangla pages as pypdf extracts them.
        text = "্ িংল ভেি কৃমি গভ্িণ  ইনমস্টটিউট ক ভজর প্রমতটি স্তভর ্ মর িস্য কতরন যি"
        self.assertTrue(ingest.looks_garbled_bangla(text))

    def test_legacy_font(self):
        self.assertTrue(ingest.looks_garbled_bangla("evsjv‡`k K…wl M‡elYv Bbw÷wUDU ‡U‡gv‡U¨v"))


class LexicalTermsTests(SimpleTestCase):
    def test_bangla_question_gets_english_terms(self):
        terms = retrieval.lexical_terms("টমেটো কীভাবে সংরক্ষণ করব?")
        self.assertIn("storage", terms)
        self.assertIn("tomato", terms)

    def test_english_question_keeps_its_words(self):
        terms = retrieval.lexical_terms("How should bananas be transported?")
        self.assertIn("bananas", terms)
        self.assertIn("transport", terms)
        self.assertNotIn("how", terms)


class FakeEmbedder:
    """Deterministic embedder for tests: a fixed axis per keyword."""

    name = "fake"
    AXES = ["tomato", "banana", "shade", "crate"]

    def embed(self, texts, mode):
        vectors = []
        for text in texts:
            v = [0.0] * 384
            for i, word in enumerate(self.AXES):
                if word in text.lower():
                    v[i] = 1.0
            v[383] = 0.1
            norm = sum(x * x for x in v) ** 0.5
            vectors.append([x / norm for x in v])
        return vectors


class CropFilterTests(TestCase):
    def setUp(self):
        doc = SourceDocument.objects.create(file_name="a.pdf", title="A", publisher="P")
        Chunk.objects.create(document=doc, page=1, position=0, text="tomato", crop_tags="tomato")
        Chunk.objects.create(document=doc, page=2, position=1, text="mango", crop_tags="mango")
        Chunk.objects.create(document=doc, page=3, position=2, text="general", crop_tags="")
        Chunk.objects.create(document=doc, page=4, position=3, text="both", crop_tags="banana,tomato")

    def test_crop_plus_general(self):
        texts = sorted(retrieval.crop_filter(Chunk.objects.all(), "tomato").values_list("text", flat=True))
        self.assertEqual(texts, ["both", "general", "tomato"])

    def test_no_crop_means_all(self):
        self.assertEqual(retrieval.crop_filter(Chunk.objects.all(), None).count(), 4)


@needs_postgres
class PgvectorRetrievalTests(TestCase):
    def setUp(self):
        embed = FakeEmbedder()
        doc = SourceDocument.objects.create(file_name="t.pdf", title="Tomato guide", publisher="FAO", url="https://example.org/t.pdf")
        for i, (text, crops) in enumerate([("Keep tomato crates in shade", "tomato"), ("Banana ripening rooms", "banana"), ("Clean crate handling", "")]):
            Chunk.objects.create(document=doc, page=i + 1, position=i, text=text, crop_tags=crops, embedding=embed.embed([text], "passage")[0])

    def test_semantic_top_hit_and_threshold(self):
        with self.settings(RETRIEVAL_THRESHOLD=0.5):
            result = retrieval.retrieve("tomato shade", "tomato", FakeEmbedder())
        self.assertEqual(result.mode, retrieval.SEMANTIC)
        self.assertTrue(result.found)
        self.assertEqual(result.passages[0].text, "Keep tomato crates in shade")
        self.assertNotIn("Banana ripening rooms", [p.text for p in result.passages])

    def test_below_threshold_is_not_found(self):
        with self.settings(RETRIEVAL_THRESHOLD=0.99):
            self.assertFalse(retrieval.retrieve("papaya", "tomato", FakeEmbedder()).found)

    def test_lexical_fallback_when_embedder_unavailable(self):
        class Broken:
            name = "broken"

            def embed(self, texts, mode):
                raise retrieval.EmbedderUnavailable("down")

        result = retrieval.retrieve("টমেটো ছায়ায় রাখব", "tomato", Broken())
        self.assertEqual(result.mode, retrieval.LEXICAL)
        self.assertTrue(result.found)
        self.assertEqual(result.passages[0].text, "Keep tomato crates in shade")
