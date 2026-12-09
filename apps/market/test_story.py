"""
The acceptance story from AGENT.md section 1 as one integration test.

Weather is a constant 25 C forecast. The advice providers are mocked, and so
is retrieval, because the test database (SQLite) has no pgvector.
"""

from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.common.i18n import STRINGS
from apps.knowledge import retrieval
from apps.lots.models import Crop, District, Lot
from apps.market.models import BuyRequest
from apps.market.tests import demo_mode, weather

TOMATO_PASSAGE = retrieval.Passage(
    1, "Post-harvest management of tomato", 9, "https://www.fao.org/3/i8236en/I8236EN.pdf",
    "Pick tomatoes during the cooler part of the day and keep the harvested fruits in a shaded area soon after picking.", 0.9,
    "Post-harvest management _of tomato for quality and i8236en.pdf",
)


class FakeProvider:
    """Answers translation and advice prompts with fixed, valid replies."""

    name = "groq"
    label = "Groq (mock)"

    def __init__(self):
        self.calls = 0

    def complete_json(self, messages, language):
        self.calls += 1
        if '"english"' in messages[0]["content"]:
            return {"english": "How can I keep tomatoes fresh until the evening after harvesting?"}
        return {"answer": "তোলা টমেটো দিনের ঠান্ডা সময়ে তুলে সঙ্গে সঙ্গে ছায়ায় রাখুন।", "citations": ["P1"]}


class AcceptanceStoryTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)

    def setUp(self):
        cache.clear()
        for patcher in weather():
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_acceptance_story(self):
        provider = FakeProvider()
        with demo_mode(True), mock.patch("apps.knowledge.providers.base.providers_in_order", return_value=[provider]), mock.patch(
            "apps.knowledge.translation.providers_in_order", return_value=[provider]
        ):
            # 1. The farmer opens the site in Bangla and logs in with one click.
            home = self.client.get("/")
            self.assertContains(home, '<html lang="bn">')
            self.assertRedirects(self.client.post("/accounts/demo/farmer/"), "/lots/", fetch_redirect_response=False)

            # 2. The farmer adds 200 kg of red tomato harvested this morning.
            harvested = timezone.localtime() - timedelta(hours=3)
            response = self.client.post(
                "/lots/new/",
                {
                    "crop": Crop.objects.get(slug="tomato-red").pk,
                    "quantity_kg": "২০০",
                    "harvested_at": harvested.strftime("%Y-%m-%dT%H:%M"),
                    "district": District.objects.get(name_en="Dhaka").pk,
                    "storage_condition": "shade",
                },
            )
            lot = Lot.objects.get(is_sample=False)
            self.assertRedirects(response, f"/lots/{lot.pk}/", fetch_redirect_response=False)
            self.assertEqual(lot.quantity_kg, 200)

            # 3. The app shows the remaining time range and which weather it used.
            page = self.client.get(f"/lots/{lot.pk}/")
            self.assertContains(page, "আনুমানিক বাকি সময়")
            self.assertContains(page, "পূর্বাভাস:")

            # 4. Local price against a city market three hours away: net taka, risk, break even, recommendation.
            plan = self.client.post(
                f"/lots/{lot.pk}/plan/",
                {
                    "now-price_per_kg": "18", "now-transport_cost": "0", "now-other_cost": "0", "now-hours": "0", "now-condition": "shade",
                    "market-price_per_kg": "26", "market-transport_cost": "1200", "market-other_cost": "200", "market-hours": "3",
                    "market-condition": "closed_vehicle", "hold-price_per_kg": "", "hold-transport_cost": "", "hold-other_cost": "",
                    "hold-hours": "", "hold-condition": "shade",
                },
                headers={"HX-Request": "true"},
            )
            rows = plan.context["plan"]["rows"]
            self.assertEqual([r["net"] for r in rows], ["৩,৬০০", "৩,৮০০"])
            self.assertTrue(rows[1]["recommended"])
            self.assertIn("%", rows[1]["break_even"])
            self.assertContains(plan, STRINGS["risk_safe"]["bn"])
            self.assertIn(STRINGS["option_market"]["bn"], plan.context["plan"]["reason"])

            # 5. A Bangla question gets a cited Bangla answer with source snippets.
            found = retrieval.RetrievalResult([TOMATO_PASSAGE], retrieval.SEMANTIC, True)
            with mock.patch("apps.knowledge.answer.retrieve", return_value=found):
                advice = self.client.post(f"/lots/{lot.pk}/advice/", {"question": "ফসল তোলার পর সন্ধ্যা পর্যন্ত টমেটো কীভাবে ভালো রাখব?"}, headers={"HX-Request": "true"})
            self.assertContains(advice, "ছায়ায় রাখুন")
            self.assertContains(advice, "Post-harvest management of tomato")
            self.assertContains(advice, "https://www.fao.org/3/i8236en/I8236EN.pdf")
            self.assertContains(advice, STRINGS["disclaimer"]["bn"])

            # 6. A question the sources do not cover says so, without calling a model.
            calls_before = provider.calls
            nothing = retrieval.RetrievalResult([], retrieval.SEMANTIC, False)
            with mock.patch("apps.knowledge.answer.retrieve", return_value=nothing), mock.patch(
                "apps.knowledge.answer.translate_to_english", return_value="What is the tomato price in Dhaka today?"
            ):
                not_found = self.client.post(f"/lots/{lot.pk}/advice/", {"question": "আজ ঢাকায় টমেটোর দাম কত?"}, headers={"HX-Request": "true"})
            self.assertContains(not_found, STRINGS["advice_not_found"]["bn"])
            self.assertEqual(provider.calls, calls_before)

            # 7. The farmer publishes the lot; a buyer sees it near the top and sends a request; the farmer accepts.
            self.client.post(f"/lots/{lot.pk}/publish/")
            lot.refresh_from_db()
            self.assertEqual(lot.status, Lot.Status.LISTED)

            self.client.post("/accounts/logout/")
            self.assertRedirects(self.client.post("/accounts/demo/buyer/"), "/market/", fetch_redirect_response=False)
            board = [row["entry"].lot for row in self.client.get("/market/").context["rows"]]
            self.assertIn(lot, board[:3])
            self.client.post(f"/market/lots/{lot.pk}/request/", {"quantity_kg": "200", "offered_price": "24", "message": "আজ বিকেলে নেব"})
            request = BuyRequest.objects.get(lot=lot)
            self.assertNotContains(self.client.get("/market/requests/"), "01700000001")

            self.client.post("/accounts/logout/")
            self.client.post("/accounts/demo/farmer/")
            self.client.post(f"/market/requests/{request.pk}/accept/")
            request.refresh_from_db()
            lot.refresh_from_db()
            self.assertEqual(request.status, BuyRequest.Status.ACCEPTED)
            self.assertEqual(lot.status, Lot.Status.RESERVED)
            self.assertContains(self.client.get(f"/lots/{lot.pk}/"), 'href="tel:01700000002"')

            self.client.post("/accounts/logout/")
            self.client.post("/accounts/demo/buyer/")
            self.assertContains(self.client.get("/market/requests/"), 'href="tel:01700000001"')
            self.assertNotIn(lot, [row["entry"].lot for row in self.client.get("/market/").context["rows"]])
