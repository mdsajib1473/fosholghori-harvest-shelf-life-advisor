"""Tests for the reference data seed."""

from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase

from .models import Crop, District


class SeedReferenceTests(TestCase):
    def setUp(self):
        call_command("seed_reference", verbosity=0)

    def test_all_districts_and_divisions(self):
        self.assertEqual(District.objects.count(), 64)
        self.assertEqual(District.objects.values("division").distinct().count(), 8)
        counts = {d: District.objects.filter(division=d).count() for d in District.Division.values}
        self.assertEqual(
            counts,
            {"Barishal": 6, "Chattogram": 11, "Dhaka": 13, "Khulna": 10, "Mymensingh": 4, "Rajshahi": 8, "Rangpur": 8, "Sylhet": 4},
        )

    def test_coordinates_inside_bangladesh(self):
        for d in District.objects.all():
            self.assertTrue(Decimal("20.5") <= d.latitude <= Decimal("26.7"), d)
            self.assertTrue(Decimal("88.0") <= d.longitude <= Decimal("92.7"), d)

    def test_every_row_has_source(self):
        self.assertFalse(District.objects.filter(source_url="").exists())
        self.assertFalse(Crop.objects.filter(source_url="").exists())
        for crop in Crop.objects.exclude(min_safe_temp=None):
            self.assertTrue(crop.min_safe_temp_source_url, crop)

    def test_crop_values_match_fao_tables(self):
        red = Crop.objects.get(slug="tomato-red")
        self.assertEqual((red.ref_temp_low, red.ref_temp_high, red.life_days_low, red.life_days_high), (8, 10, 8, 10))
        self.assertEqual(red.min_safe_temp, 10)
        cauliflower = Crop.objects.get(slug="cauliflower")
        self.assertEqual((cauliflower.life_days_low, cauliflower.life_days_high), (21, 28))
        self.assertIsNone(cauliflower.min_safe_temp)
        self.assertEqual(Crop.objects.count(), 7)

    def test_idempotent(self):
        call_command("seed_reference", verbosity=0)
        self.assertEqual(District.objects.count(), 64)
        self.assertEqual(Crop.objects.count(), 7)


class QuickCheckViewTests(TestCase):
    """Public quick check page. Weather is mocked: a constant 25 C forecast."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)
        cls.dhaka = District.objects.get(name_en="Dhaka")

    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def params(self, **overrides):
        data = {"crop": "tomato", "maturity": "red", "hours": "0", "district": str(self.dhaka.pk), "storage": "shade"}
        data.update(overrides)
        return data

    def get_with_weather(self, data, temp=25.0, **headers):
        from unittest import mock

        from apps.weather import client
        from apps.weather.client import HourlySeries

        series = HourlySeries(temps=[temp] * 240, elapsed_hours=int(data["hours"]), source=client.FORECAST)
        with mock.patch("apps.lots.services.hourly_series", return_value=series):
            return self.client.get("/quick/", data, headers=headers)

    def test_no_login_needed_and_form_shown(self):
        response = self.client.get("/quick/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="crop" value="tomato"')
        self.assertContains(response, 'hx-get="/quick/"')
        self.assertNotContains(response, "quick-result-heading")

    def test_red_tomato_result(self):
        response = self.get_with_weather(self.params())
        self.assertContains(response, '<html lang="bn">')
        # 2.03 to 2.53 days at 25 C: 49 to 61 hours, shown in Bangla digits as the panel's big figure
        self.assertContains(response, "আনুমানিক বাকি সময়")
        self.assertContains(response, "৪৯ থেকে ৬১</span>")
        self.assertContains(response, "আরও ৪৯ থেকে ৬১ ঘণ্টা ভালো থাকতে পারে")
        self.assertContains(response, "পূর্বাভাস:")
        self.assertContains(response, "Open-Meteo.com")
        # The result header shows the red tomato photo beside the heading.
        self.assertContains(response, 'src="/static/img/crops/tomato-red.jpg" alt="স্তূপ করা লাল টমেটো" width="960" height="640" loading="lazy" decoding="async" class="h-16 w-16')
        from apps.common.i18n import STRINGS

        self.assertContains(response, STRINGS["disclaimer"]["bn"])
        self.assertContains(response, STRINGS["method_limits"]["bn"])

    def test_htmx_returns_partial(self):
        response = self.get_with_weather(self.params(), HX_Request="true")
        self.assertNotContains(response, "<html")
        self.assertContains(response, 'id="quick-panel"')
        self.assertContains(response, 'aria-live="polite"')
        # Method and limits is open in the swapped result, still a closable disclosure.
        self.assertContains(response, '<details open class="rounded border border-line bg-surface">', count=1)

    def test_english(self):
        from django.conf import settings

        self.client.cookies[settings.FG_LANG_COOKIE] = "en"
        response = self.get_with_weather(self.params(crop="cauliflower", maturity=""), temp=20.0)
        # 2.80 to 3.73 days at 20 C: 67 to 90 hours
        self.assertContains(response, "67 to 90</span>")
        self.assertContains(response, "Estimated time left")
        self.assertContains(response, "Result: Cauliflower, Dhaka")

    def test_closed_vehicle_offset_shortens_life(self):
        shade = self.get_with_weather(self.params(crop="brinjal", maturity=""))
        vehicle = self.get_with_weather(self.params(crop="brinjal", maturity="", storage="closed_vehicle"))
        self.assertEqual(shade.context["result"].offset, 0.0)
        self.assertEqual(vehicle.context["result"].offset, 8.0)
        self.assertLess(
            vehicle.context["result"].estimate.remaining_hours_pessimistic,
            shade.context["result"].estimate.remaining_hours_pessimistic,
        )
        self.assertContains(vehicle, "৮ ডিগ্রি যোগ")

    def test_chilling_warning_shown(self):
        response = self.get_with_weather(self.params(), temp=4.0)
        self.assertTrue(response.context["result"].estimate.chilling)
        self.assertContains(response, "ঠান্ডায় ক্ষতি")

    def test_hours_out_of_range(self):
        response = self.client.get("/quick/", self.params(hours="80"))
        self.assertContains(response, 'aria-invalid="true"')
        self.assertNotIn("result", response.context)

    def test_tomato_needs_maturity(self):
        response = self.client.get("/quick/", self.params(maturity=""))
        self.assertNotIn("result", response.context)

    def test_weather_failure_shows_fallback_label(self):
        from unittest import mock

        from apps.weather import client

        with mock.patch.object(client, "get_json", side_effect=TimeoutError):
            response = self.client.get("/quick/", self.params(hours="6"))
        self.assertEqual(response.context["result"].weather_source, client.SEASONAL)
        self.assertContains(response, "বিকল্প: পূর্বাভাস পাওয়া যায়নি")
        self.assertContains(response, "ঢাকা বিভাগের")

    def test_cabbage_shows_caution(self):
        response = self.get_with_weather(self.params(crop="cabbage", maturity=""))
        self.assertContains(response, "সতর্কতা: বাঁধাকপির FAO আয়ু")

    def test_other_crops_have_no_caution(self):
        response = self.get_with_weather(self.params())
        self.assertNotContains(response, "সতর্কতা:")
