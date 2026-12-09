"""Phase 3 tests: lot permissions, validation bounds, the rescue plan view and the dashboard."""

import re
from datetime import timedelta
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.common.i18n import STRINGS
from apps.weather.client import FORECAST, HourlySeries

from .models import Crop, District, Lot, SaleOption


def constant_weather(temp: float):
    """Patch the weather used by the services with a constant hourly temperature."""

    def series(division, latitude, longitude, elapsed_hours, now, **kwargs):
        """Constant forecast covering the lot plus ten days."""
        return HourlySeries(temps=[temp] * (elapsed_hours + 240), elapsed_hours=elapsed_hours, source=FORECAST)

    return mock.patch("apps.lots.services.hourly_series", side_effect=series)


class LotTestCase(TestCase):
    """Seeded reference data, two farmers, one buyer, weather at a constant 25 C."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)
        cls.dhaka = District.objects.get(name_en="Dhaka")
        cls.red_tomato = Crop.objects.get(slug="tomato-red")
        cls.farmer = User.objects.create_user("farmer_a", password="pw-a-12345", role=User.Role.FARMER, district=cls.dhaka, phone="01711111111")
        cls.other = User.objects.create_user("farmer_b", password="pw-b-12345", role=User.Role.FARMER, district=cls.dhaka, phone="01722222222")
        cls.buyer = User.objects.create_user("buyer_c", password="pw-c-12345", role=User.Role.BUYER, district=cls.dhaka, phone="01733333333")

    def setUp(self):
        cache.clear()
        patcher = constant_weather(25.0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def make_lot(self, farmer=None, crop=None, hours_ago=0, **extra):
        return Lot.objects.create(
            farmer=farmer or self.farmer,
            crop=crop or self.red_tomato,
            quantity_kg=200,
            harvested_at=timezone.now() - timedelta(hours=hours_ago),
            district=self.dhaka,
            **extra,
        )

    def lot_post(self, **overrides):
        data = {
            "crop": str(self.red_tomato.pk),
            "quantity_kg": "200",
            "harvested_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
            "district": str(self.dhaka.pk),
            "storage_condition": "shade",
        }
        data.update(overrides)
        return data

    def plan_post(self, **overrides):
        data = {}
        for kind, values in settings.SAMPLE_SALE_OPTIONS.items():
            for name, value in values.items():
                data[f"{kind}-{name}"] = str(value)
        data.update(overrides)
        return data


class PermissionTests(LotTestCase):
    def test_anonymous_redirected_to_login(self):
        lot = self.make_lot()
        for url in ("/lots/", "/lots/new/", f"/lots/{lot.pk}/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn("/accounts/login/", response["Location"])

    def test_buyer_refused(self):
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get("/lots/").status_code, 403)
        self.assertEqual(self.client.get("/lots/new/").status_code, 403)

    def test_other_farmer_refused_everywhere(self):
        lot = self.make_lot()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f"/lots/{lot.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/lots/{lot.pk}/edit/").status_code, 404)
        self.assertEqual(self.client.post(f"/lots/{lot.pk}/edit/", self.lot_post(quantity_kg="1")).status_code, 404)
        self.assertEqual(self.client.post(f"/lots/{lot.pk}/close/").status_code, 404)
        self.assertEqual(self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post()).status_code, 404)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_kg, 200)
        self.assertEqual(lot.status, Lot.Status.DRAFT)
        self.assertFalse(lot.sale_options.exists())

    def test_dashboard_shows_only_own_lots(self):
        self.make_lot()
        theirs = self.make_lot(farmer=self.other, crop=Crop.objects.get(slug="papaya"))
        self.client.force_login(self.farmer)
        response = self.client.get("/lots/")
        self.assertNotContains(response, f"/lots/{theirs.pk}/")


class LotFormValidationTests(LotTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.farmer)

    def post_errors(self, **overrides):
        return self.client.post("/lots/new/", self.lot_post(**overrides))

    def test_valid_lot_created_with_owner(self):
        response = self.post_errors()
        lot = Lot.objects.get()
        self.assertRedirects(response, f"/lots/{lot.pk}/", fetch_redirect_response=False)
        self.assertEqual(lot.farmer, self.farmer)

    def test_quantity_bounds(self):
        limit = settings.LOT_MAX_QUANTITY_KG
        for bad in ("0", "-5", str(limit + 1)):
            response = self.post_errors(quantity_kg=bad)
            self.assertContains(response, 'aria-invalid="true"', msg_prefix=bad)
            self.assertContains(response, STRINGS["err_quantity"]["bn"].format(max="৫০০০০"))
        self.assertFalse(Lot.objects.exists())
        self.post_errors(quantity_kg=str(limit))
        self.assertEqual(Lot.objects.count(), 1)

    def test_bangla_digits_accepted(self):
        self.post_errors(quantity_kg="২০০")
        self.assertEqual(Lot.objects.get().quantity_kg, 200)

    def test_harvest_not_in_future(self):
        future = (timezone.localtime() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
        self.assertContains(self.post_errors(harvested_at=future), STRINGS["err_harvest_future"]["bn"])
        self.assertFalse(Lot.objects.exists())

    def test_harvest_within_72_hours(self):
        old = (timezone.localtime() - timedelta(hours=73)).strftime("%Y-%m-%dT%H:%M")
        self.assertContains(self.post_errors(harvested_at=old), STRINGS["err_harvest_old"]["bn"].format(max="৭২"))
        ok = (timezone.localtime() - timedelta(hours=71)).strftime("%Y-%m-%dT%H:%M")
        self.post_errors(harvested_at=ok)
        self.assertEqual(Lot.objects.count(), 1)

    def test_edit_keeps_old_harvest_time(self):
        lot = self.make_lot(hours_ago=100)
        data = self.lot_post(quantity_kg="150", harvested_at=timezone.localtime(lot.harvested_at).strftime("%Y-%m-%dT%H:%M"))
        lot.harvested_at = lot.harvested_at.replace(second=0, microsecond=0)
        lot.save()
        self.client.post(f"/lots/{lot.pk}/edit/", data)
        lot.refresh_from_db()
        self.assertEqual(lot.quantity_kg, 150)

    def test_every_field_has_a_label(self):
        response = self.client.get("/lots/new/")
        for name in ("crop", "quantity_kg", "harvested_at", "district"):
            self.assertContains(response, f'for="id_{name}"')


class RescuePlanViewTests(LotTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.farmer)

    def test_detail_shows_sample_plan(self):
        lot = self.make_lot()
        response = self.client.get(f"/lots/{lot.pk}/")
        self.assertContains(response, STRINGS["plan_sample_note"]["bn"])
        self.assertContains(response, STRINGS["plan_table_caption_sample"]["bn"])
        self.assertContains(response, "পূর্বাভাস:")
        self.assertEqual(len(response.context["plan"]["rows"]), 3)

    def test_post_saves_options_and_recommends_highest_net(self):
        lot = self.make_lot()
        response = self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post(), headers={"HX-Request": "true"})
        self.assertNotContains(response, "<html")
        self.assertContains(response, 'id="plan-panel"')
        self.assertEqual(lot.sale_options.count(), 3)
        self.assertFalse(lot.sale_options.filter(is_sample=True).exists())
        self.assertEqual(lot.sale_options.get(kind="hold").hold_hours, 12)
        plan = response.context["plan"]
        # now 3,600, market 5,200 - 1,400 = 3,800, hold 4,400; all Safe at 25 C
        self.assertEqual([r["net"] for r in plan["rows"]], ["৩,৬০০", "৩,৮০০", "৪,৪০০"])
        self.assertTrue(plan["rows"][2]["recommended"])
        self.assertIn(STRINGS["option_hold"]["bn"], plan["reason"])
        self.assertEqual(plan["rows"][0]["break_even"], STRINGS["break_even_na"]["bn"])
        # market: 1 - (3600 + 1400) / 5200 = 3.8 percent; hold: 1 - 3600 / 4400 = 18.2 percent
        self.assertIn("৪%", plan["rows"][1]["break_even"])
        self.assertIn("১৮%", plan["rows"][2]["break_even"])
        self.assertContains(response, STRINGS["risk_safe"]["bn"])

    def test_time_left_after_travel_uses_lot_condition(self):
        lot = self.make_lot()
        response = self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post(**{"now-hours": "3", "now-condition": "shade"}))
        rows = response.context["plan"]["rows"]
        # same 3 hours: in a closed vehicle more life is used, so less is left; afterwards both are in shade
        self.assertNotEqual(rows[0]["left"], rows[1]["left"])
        from apps.lots.services import OptionInput, rescue_plan

        plan = rescue_plan(lot, [OptionInput("now", 18, 0, 0, 3, "shade"), OptionInput("market", 26, 1200, 200, 3, "closed_vehicle")], timezone.now())
        shade_left, vehicle_left = plan.rows[0].remaining_after[0], plan.rows[1].remaining_after[0]
        used_gap = plan.rows[1].result.used_pessimistic - plan.rows[0].result.used_pessimistic
        life_hours_at_25 = 8 * 2.6879 / 10.6066 * 24
        self.assertAlmostEqual(shade_left - vehicle_left, used_gap * life_hours_at_25, places=1)

    def test_optional_option_skipped(self):
        lot = self.make_lot()
        self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post(**{"market-price_per_kg": ""}))
        self.assertEqual(sorted(lot.sale_options.values_list("kind", flat=True)), ["hold", "now"])

    def test_price_and_cost_bounds(self):
        lot = self.make_lot()
        cases = {
            "now-price_per_kg": [str(settings.PRICE_PER_KG_MIN - 1), str(settings.PRICE_PER_KG_MAX + 1), ""],
            "market-transport_cost": ["-1", str(settings.OPTION_COST_MAX + 1)],
            "hold-hours": [str(settings.OPTION_MAX_HOURS + 1), "-2"],
        }
        for field, values in cases.items():
            for value in values:
                response = self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post(**{field: value}), headers={"HX-Request": "true"})
                self.assertContains(response, 'aria-invalid="true"', msg_prefix=f"{field}={value}")
                self.assertNotIn("plan", response.context)
        self.assertFalse(lot.sale_options.exists())

    def test_all_unsafe_recommends_selling_now(self):
        lot = self.make_lot(hours_ago=70)
        response = self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post())
        plan = response.context["plan"]
        self.assertTrue(plan["all_unsafe"])
        self.assertTrue(plan["rows"][0]["recommended"])
        self.assertEqual(plan["reason"], STRINGS["rec_all_unsafe"]["bn"])
        # The ledger marks no Unsafe row as recommended; the reason line says to sell now.
        self.assertNotContains(response, STRINGS["rec_highest_safe"]["bn"])
        self.assertNotContains(response, "border-l-4 border-primary")

    def test_ledger_marks_recommended_row_and_scales_bars(self):
        lot = self.make_lot()
        response = self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post(), headers={"HX-Request": "true"})
        rows = response.context["plan"]["rows"]
        # nets 3,600, 3,800 and 4,400: bars are scaled to the largest
        self.assertEqual([r["bar_pct"] for r in rows], [82, 86, 100])
        html = response.content.decode()
        self.assertEqual(html.count(STRINGS["rec_highest_safe"]["bn"]), 1)
        self.assertEqual(html.count("border-l-4 border-primary"), 1)
        self.assertIn('<ol class="divide-y divide-line">', html)
        self.assertNotIn("<table", html)
        self.assertNotIn('class="alert', html)

    def test_method_and_limits_open_on_the_lot_page(self):
        lot = self.make_lot()
        response = self.client.get(f"/lots/{lot.pk}/")
        self.assertContains(response, '<details open class="rounded border border-line bg-surface">', count=1)

    def test_lot_page_starts_with_the_crop_photo(self):
        lot = self.make_lot()
        html = self.client.get(f"/lots/{lot.pk}/").content.decode()
        main = html[html.index('id="main"'):]
        self.assertTrue(main.index('/static/img/crops/') < main.index("<h1"))
        # Visible at load, so eager; every other crop photo stays lazy.
        top = re.search(r'<img src="/static/img/crops/[^>]*>', main).group(0)
        self.assertIn('loading="eager" fetchpriority="high"', top)
        # 4:3 like every crop photo frame, so a portrait photo is not cut to a thin band.
        self.assertIn("aspect-[4/3]", top)

    def test_cabbage_note_on_lot_page(self):
        lot = self.make_lot(crop=Crop.objects.get(slug="cabbage"))
        self.assertContains(self.client.get(f"/lots/{lot.pk}/"), "সতর্কতা: বাঁধাকপির FAO আয়ু")

    def test_english_digits_and_labels(self):
        lot = self.make_lot()
        self.client.cookies[settings.FG_LANG_COOKIE] = "en"
        response = self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post())
        self.assertEqual(response.context["plan"]["rows"][2]["net"], "4,400")
        self.assertContains(response, "Hold and sell later")

    def test_close_then_no_edit_or_plan(self):
        lot = self.make_lot()
        self.assertRedirects(self.client.post(f"/lots/{lot.pk}/close/"), "/lots/", fetch_redirect_response=False)
        lot.refresh_from_db()
        self.assertEqual(lot.status, Lot.Status.CLOSED)
        self.assertRedirects(self.client.get(f"/lots/{lot.pk}/edit/"), f"/lots/{lot.pk}/", fetch_redirect_response=False)
        self.client.post(f"/lots/{lot.pk}/plan/", self.plan_post())
        self.assertFalse(SaleOption.objects.exists())


class DashboardTests(LotTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.farmer)

    def test_empty_state(self):
        response = self.client.get("/lots/")
        self.assertContains(response, STRINGS["lots_empty_title"]["bn"])
        self.assertContains(response, 'href="/lots/new/"')

    def test_most_urgent_first_with_countdown(self):
        fresh = self.make_lot(crop=Crop.objects.get(slug="tomato-mature-green"))
        urgent = self.make_lot(hours_ago=30)
        closed = self.make_lot(crop=Crop.objects.get(slug="papaya"), status=Lot.Status.CLOSED)
        response = self.client.get("/lots/")
        lots = [e["lot"] for e in response.context["entries"]]
        self.assertEqual(lots, [urgent, fresh])
        self.assertEqual(list(response.context["closed"]), [closed])
        self.assertContains(response, "ঘণ্টা বাকি", count=2)
        self.assertContains(response, STRINGS["lots_closed_title"]["bn"])


class SingleFigureTests(TestCase):
    """Brinjal has one FAO life value, so low and high are equal."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)

    def get(self, lang):
        self.client.cookies[settings.FG_LANG_COOKIE] = lang
        params = {"crop": "brinjal", "maturity": "", "hours": "0", "district": str(District.objects.get(name_en="Dhaka").pk), "storage": "shade"}
        with constant_weather(25.0):
            return self.client.get("/quick/", params)

    def test_one_figure_and_no_window(self):
        response = self.get("bn")
        # 1.98 days at 25 C is about 48 hours
        self.assertContains(response, "প্রায় ৪৮</span>")
        self.assertContains(response, "আরও প্রায় ৪৮ ঘণ্টা ভালো থাকতে পারে")
        self.assertNotContains(response, "থেকে ৪৮ ঘণ্টা")
        self.assertNotContains(response, 'class="gauge-window')
        self.assertNotContains(response, STRINGS["gauge_range"]["bn"])

    def test_english(self):
        response = self.get("en")
        self.assertContains(response, "About 48</span>")
        self.assertContains(response, "It may stay good for about 48 more hours")
        self.assertNotContains(response, 'class="gauge-window')

    def test_range_still_shows_window(self):
        self.client.cookies[settings.FG_LANG_COOKIE] = "bn"
        params = {"crop": "tomato", "maturity": "red", "hours": "0", "district": str(District.objects.get(name_en="Dhaka").pk), "storage": "shade"}
        with constant_weather(25.0):
            response = self.client.get("/quick/", params)
        self.assertContains(response, 'class="gauge-window')
