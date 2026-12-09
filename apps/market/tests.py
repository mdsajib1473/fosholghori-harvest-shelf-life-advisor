"""Phase 6 tests: publish, buyer board, requests, accept and decline, contact visibility, demo mode."""

import importlib
from contextlib import contextmanager
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import clear_url_caches
from django.utils import timezone

from apps.accounts.models import User
from apps.common.i18n import STRINGS
from apps.lots.models import Crop, District, Lot
from apps.weather.client import FORECAST, HourlySeries

from .models import BuyRequest


def weather(temp=25.0):
    """Constant hourly weather for lots, and a countable forecast fetch."""

    def series(division, latitude, longitude, elapsed_hours, now, **kwargs):
        return HourlySeries(temps=[temp] * (elapsed_hours + 240), elapsed_hours=elapsed_hours, source=FORECAST)

    return mock.patch("apps.lots.services.hourly_series", side_effect=series), mock.patch(
        "apps.lots.services.fetch_forecast", return_value={"time": [], "temperature_2m": []}
    )


class MarketTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)
        cls.dhaka = District.objects.get(name_en="Dhaka")
        cls.gazipur = District.objects.get(name_en="Gazipur")
        cls.tomato = Crop.objects.get(slug="tomato-red")
        cls.brinjal = Crop.objects.get(slug="brinjal")
        cls.farmer = User.objects.create_user("m_farmer", password="x-12345678", role="farmer", district=cls.dhaka, phone="01711111111")
        cls.other_farmer = User.objects.create_user("m_farmer2", password="x-12345678", role="farmer", district=cls.dhaka, phone="01722222222")
        cls.buyer = User.objects.create_user("m_buyer", password="x-12345678", role="buyer", district=cls.dhaka, phone="01733333333")
        cls.buyer2 = User.objects.create_user("m_buyer2", password="x-12345678", role="buyer", district=cls.dhaka, phone="01744444444")

    def setUp(self):
        cache.clear()
        series_patch, fetch_patch = weather()
        series_patch.start()
        self.fetch = fetch_patch.start()
        self.addCleanup(series_patch.stop)
        self.addCleanup(fetch_patch.stop)

    def lot(self, crop=None, hours_ago=2, status=Lot.Status.LISTED, district=None, farmer=None, kg=200):
        return Lot.objects.create(
            farmer=farmer or self.farmer, crop=crop or self.tomato, quantity_kg=kg,
            harvested_at=timezone.now() - timedelta(hours=hours_ago), district=district or self.dhaka, status=status,
        )


class PublishTests(MarketTestCase):
    def test_draft_to_listed(self):
        lot = self.lot(status=Lot.Status.DRAFT)
        self.client.force_login(self.farmer)
        self.client.post(f"/lots/{lot.pk}/publish/")
        lot.refresh_from_db()
        self.assertEqual(lot.status, Lot.Status.LISTED)

    def test_expired_lot_cannot_be_listed(self):
        lot = self.lot(status=Lot.Status.DRAFT, hours_ago=70)
        self.client.force_login(self.farmer)
        self.client.post(f"/lots/{lot.pk}/publish/")
        lot.refresh_from_db()
        self.assertEqual(lot.status, Lot.Status.DRAFT)

    def test_only_owner_and_farmers(self):
        lot = self.lot(status=Lot.Status.DRAFT)
        self.client.force_login(self.other_farmer)
        self.assertEqual(self.client.post(f"/lots/{lot.pk}/publish/").status_code, 404)
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.post(f"/lots/{lot.pk}/publish/").status_code, 403)
        lot.refresh_from_db()
        self.assertEqual(lot.status, Lot.Status.DRAFT)


class BoardTests(MarketTestCase):
    def test_buyers_only(self):
        self.assertEqual(self.client.get("/market/").status_code, 302)
        self.client.force_login(self.farmer)
        self.assertEqual(self.client.get("/market/").status_code, 403)

    def test_order_hidden_lots_and_one_fetch_per_district(self):
        urgent = self.lot(crop=self.brinjal, hours_ago=30, district=self.gazipur)
        fresh = self.lot(hours_ago=1)
        self.lot(hours_ago=2, status=Lot.Status.DRAFT)
        self.lot(hours_ago=2, status=Lot.Status.RESERVED)
        self.lot(hours_ago=2, status=Lot.Status.CLOSED)
        self.lot(hours_ago=70)  # expired: pessimistic life used up
        self.lot(hours_ago=3, district=self.gazipur)
        self.client.force_login(self.buyer)
        response = self.client.get("/market/")
        lots = [row["entry"].lot for row in response.context["rows"]]
        self.assertEqual(lots[0], urgent)
        self.assertEqual(lots[-1], fresh)
        self.assertEqual(len(lots), 3)
        self.assertEqual(self.fetch.call_count, 2)  # Dhaka and Gazipur, once each

    def test_filters(self):
        self.lot(crop=self.brinjal, district=self.gazipur)
        tomato = self.lot()
        self.client.force_login(self.buyer)
        by_district = self.client.get("/market/", {"district": self.dhaka.pk})
        self.assertEqual([r["entry"].lot for r in by_district.context["rows"]], [tomato])
        by_crop = self.client.get("/market/", {"crop": "brinjal"})
        self.assertEqual([r["entry"].lot.crop for r in by_crop.context["rows"]], [self.brinjal])
        partial = self.client.get("/market/", {"crop": "tomato"}, headers={"HX-Request": "true"})
        self.assertNotContains(partial, "<html")
        self.assertContains(partial, 'id="board-results"')

    def test_board_rows_have_a_crop_thumbnail(self):
        self.lot(crop=self.brinjal, hours_ago=2)
        self.client.force_login(self.buyer)
        html = self.client.get("/market/").content.decode()
        self.assertIn('src="/static/img/crops/brinjal.jpg"', html)
        self.assertIn("h-20 w-20 shrink-0 rounded-photo object-cover", html)

    def test_no_names_or_phones_on_board(self):
        self.lot()
        self.client.force_login(self.buyer)
        response = self.client.get("/market/")
        self.assertNotContains(response, "01711111111")
        self.assertNotContains(response, "m_farmer")


class RequestTests(MarketTestCase):
    def post_request(self, lot, user=None, **data):
        self.client.force_login(user or self.buyer)
        payload = {"quantity_kg": "100", "offered_price": "25", "message": "<b>Collect at 5 pm</b>"}
        payload.update(data)
        return self.client.post(f"/market/lots/{lot.pk}/request/", payload)

    def test_buyer_sends_request(self):
        lot = self.lot()
        response = self.post_request(lot)
        self.assertRedirects(response, "/market/requests/", fetch_redirect_response=False)
        req = BuyRequest.objects.get()
        self.assertEqual((req.buyer, req.status, req.message), (self.buyer, BuyRequest.Status.PENDING, "Collect at 5 pm"))

    def test_bounds_and_labels(self):
        lot = self.lot(kg=200)
        for data in ({"quantity_kg": "0"}, {"quantity_kg": "201"}, {"offered_price": "0"}, {"offered_price": "5000"}):
            response = self.post_request(lot, **data)
            self.assertContains(response, 'aria-invalid="true"', msg_prefix=str(data))
        self.assertFalse(BuyRequest.objects.exists())
        self.assertContains(self.client.get(f"/market/lots/{lot.pk}/request/"), 'for="id_offered_price"')

    def test_duplicate_pending_refused(self):
        lot = self.lot()
        self.post_request(lot)
        response = self.post_request(lot)
        self.assertContains(response, STRINGS["err_request_pending"]["bn"])
        self.assertEqual(BuyRequest.objects.count(), 1)

    def test_only_listed_unexpired_lots_and_only_buyers(self):
        self.assertEqual(self.post_request(self.lot(status=Lot.Status.DRAFT)).status_code, 404)
        self.assertRedirects(self.post_request(self.lot(hours_ago=70)), "/market/", fetch_redirect_response=False)
        self.assertEqual(self.post_request(self.lot(), user=self.farmer).status_code, 403)
        self.assertFalse(BuyRequest.objects.exists())


class DecisionTests(MarketTestCase):
    def setUp(self):
        super().setUp()
        self.listed = self.lot()
        self.req = BuyRequest.objects.create(lot=self.listed, buyer=self.buyer, quantity_kg=100, offered_price=25)
        self.other = BuyRequest.objects.create(lot=self.listed, buyer=self.buyer2, quantity_kg=50, offered_price=24)

    def test_phones_hidden_before_acceptance(self):
        self.client.force_login(self.farmer)
        self.assertNotContains(self.client.get(f"/lots/{self.listed.pk}/"), "01733333333")
        self.client.force_login(self.buyer)
        page = self.client.get("/market/requests/")
        self.assertNotContains(page, "01711111111")
        self.assertContains(page, STRINGS["contact_hidden"]["bn"])

    def test_accept_reserves_declines_others_and_shares_phones(self):
        self.client.force_login(self.farmer)
        self.client.post(f"/market/requests/{self.req.pk}/accept/")
        self.req.refresh_from_db(); self.other.refresh_from_db(); self.listed.refresh_from_db()
        self.assertEqual(self.req.status, BuyRequest.Status.ACCEPTED)
        self.assertEqual(self.other.status, BuyRequest.Status.DECLINED)
        self.assertEqual(self.listed.status, Lot.Status.RESERVED)
        self.assertContains(self.client.get(f"/lots/{self.listed.pk}/"), 'href="tel:01733333333"')
        self.assertNotContains(self.client.get(f"/lots/{self.listed.pk}/"), "01744444444")
        self.client.force_login(self.buyer)
        self.assertContains(self.client.get("/market/requests/"), 'href="tel:01711111111"')
        self.assertEqual(self.client.get("/market/").context["rows"], [])
        self.client.force_login(self.buyer2)
        self.assertNotContains(self.client.get("/market/requests/"), "01711111111")

    def test_decline_keeps_lot_listed(self):
        self.client.force_login(self.farmer)
        self.client.post(f"/market/requests/{self.req.pk}/decline/")
        self.req.refresh_from_db(); self.listed.refresh_from_db()
        self.assertEqual(self.req.status, BuyRequest.Status.DECLINED)
        self.assertEqual(self.listed.status, Lot.Status.LISTED)

    def test_only_the_lot_owner_decides_once(self):
        self.client.force_login(self.other_farmer)
        self.assertEqual(self.client.post(f"/market/requests/{self.req.pk}/accept/").status_code, 404)
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.post(f"/market/requests/{self.req.pk}/accept/").status_code, 403)
        self.client.force_login(self.farmer)
        self.client.post(f"/market/requests/{self.req.pk}/accept/")
        self.client.post(f"/market/requests/{self.other.pk}/accept/")
        self.other.refresh_from_db()
        self.assertEqual(self.other.status, BuyRequest.Status.DECLINED)


@contextmanager
def demo_mode(on: bool):
    """Turn DEMO_MODE on or off and rebuild the URL configuration (the demo URL is routed only when on)."""
    import apps.accounts.urls
    import config.urls

    with override_settings(DEMO_MODE=on):
        importlib.reload(apps.accounts.urls)
        importlib.reload(config.urls)
        clear_url_caches()
        try:
            yield
        finally:
            pass
    importlib.reload(apps.accounts.urls)
    importlib.reload(config.urls)
    clear_url_caches()


class DemoTests(MarketTestCase):
    def test_demo_off_no_buttons_no_url(self):
        with demo_mode(False):
            self.assertNotContains(self.client.get("/accounts/login/"), STRINGS["demo_farmer"]["bn"])
            self.assertEqual(self.client.post("/accounts/demo/farmer/").status_code, 404)

    def test_demo_on_one_click_login(self):
        with demo_mode(True):
            page = self.client.get("/accounts/login/")
            self.assertContains(page, STRINGS["demo_farmer"]["bn"])
            self.assertContains(page, STRINGS["demo_buyer"]["bn"])
            self.assertRedirects(self.client.post("/accounts/demo/farmer/"), "/lots/", fetch_redirect_response=False)
            self.assertEqual(int(self.client.session["_auth_user_id"]), User.objects.get(username="demo_farmer").pk)
            self.assertRedirects(self.client.post("/accounts/demo/buyer/"), "/market/", fetch_redirect_response=False)
            self.assertEqual(self.client.post("/accounts/demo/admin/").status_code, 404)

    def test_seed_demo_is_safe_to_rerun_and_labelled(self):
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)
        farmer = User.objects.get(username="demo_farmer")
        buyer = User.objects.get(username="demo_buyer")
        self.assertFalse(farmer.has_usable_password())
        self.assertFalse(buyer.has_usable_password())
        lots = Lot.objects.filter(farmer=farmer)
        self.assertEqual(lots.count(), 4)
        self.assertTrue(all(lot.is_sample for lot in lots))
        self.assertEqual(BuyRequest.objects.filter(buyer=buyer).count(), 1)
        self.assertTrue(all(timezone.now() - lot.harvested_at < timedelta(hours=19) for lot in lots))

    def test_stale_demo_lots_refreshed_on_login(self):
        from apps.accounts.demo import ensure_demo_data

        call_command("seed_demo", verbosity=0)
        Lot.objects.filter(farmer__username="demo_farmer").update(harvested_at=timezone.now() - timedelta(hours=80))
        _, _, refreshed = ensure_demo_data()
        self.assertTrue(refreshed)
        self.assertEqual(Lot.objects.filter(farmer__username="demo_farmer", harvested_at__lt=timezone.now() - timedelta(hours=20)).count(), 0)
        _, _, again = ensure_demo_data()
        self.assertFalse(again)

    def test_build_script_never_seeds_demo(self):
        from django.conf import settings

        self.assertNotIn("seed_demo", (settings.BASE_DIR / "build.sh").read_text(encoding="utf-8"))


class AdminPolishTests(MarketTestCase):
    def test_admin_lists_with_badges_and_read_only_log(self):
        from apps.knowledge.models import AdviceLog, Chunk, SourceDocument

        admin = User.objects.create_superuser("owner_t", password="x-12345678")
        self.client.force_login(admin)
        lot = self.lot()
        BuyRequest.objects.create(lot=lot, buyer=self.buyer, quantity_kg=10, offered_price=20)
        doc = SourceDocument.objects.create(file_name="d.pdf", title="Guide", publisher="FAO")
        Chunk.objects.create(document=doc, page=1, position=0, text="x")
        AdviceLog.objects.create(question="q", language="en", status="answered", provider="groq")
        for url, badge in (
            ("/admin/lots/lot/", "Listed"),
            ("/admin/market/buyrequest/", "Pending"),
            ("/admin/knowledge/advicelog/", "Answered"),
        ):
            response = self.client.get(url)
            self.assertContains(response, "border-radius:6px", msg_prefix=url)
            self.assertContains(response, badge, msg_prefix=url)
        self.assertContains(self.client.get(f"/admin/lots/lot/{lot.pk}/change/"), "sale_options")
        self.assertContains(self.client.get("/admin/knowledge/sourcedocument/"), '<td class="field-chunk_count">1</td>')
        self.assertEqual(self.client.get("/admin/knowledge/advicelog/add/").status_code, 403)


class DraftVisibilityTests(MarketTestCase):
    """A farmer's new lot is a draft that buyers do not see until it is listed."""

    def test_new_lot_is_hidden_until_listed_then_shown_to_another_buyer(self):
        cauliflower = Crop.objects.get(slug="cauliflower")
        harvested = timezone.localtime(timezone.now() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
        self.client.force_login(self.farmer)
        self.client.post(
            "/lots/new/",
            {"crop": cauliflower.pk, "quantity_kg": "150", "harvested_at": harvested, "district": self.gazipur.pk, "storage_condition": "shade"},
        )
        lot = Lot.objects.get(farmer=self.farmer, crop=cauliflower)
        self.assertEqual(lot.status, Lot.Status.DRAFT)

        self.client.force_login(self.buyer)
        self.assertNotContains(self.client.get("/market/"), f"/market/lots/{lot.pk}/")

        self.client.force_login(self.farmer)
        self.client.post(f"/lots/{lot.pk}/publish/")
        lot.refresh_from_db()
        self.assertEqual(lot.status, Lot.Status.LISTED)

        self.client.force_login(self.buyer)
        self.assertContains(self.client.get("/market/"), f"/market/lots/{lot.pk}/")

    def test_draft_is_explained_to_the_farmer(self):
        cauliflower = Crop.objects.get(slug="cauliflower")
        harvested = timezone.localtime(timezone.now() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
        self.client.force_login(self.farmer)
        response = self.client.post(
            "/lots/new/",
            {"crop": cauliflower.pk, "quantity_kg": "150", "harvested_at": harvested, "district": self.gazipur.pk, "storage_condition": "shade"},
            follow=True,
        )
        lot = Lot.objects.get(farmer=self.farmer, crop=cauliflower)
        hidden = STRINGS["status_draft_hidden"]["bn"]
        self.assertContains(response, STRINGS["msg_lot_saved_draft"]["bn"].replace('"', "&quot;"))
        self.assertContains(response, hidden)
        self.assertContains(response, f'action="/lots/{lot.pk}/publish/"')
        self.assertContains(response, STRINGS["lot_publish"]["bn"])
        self.assertContains(self.client.get("/lots/"), hidden)
