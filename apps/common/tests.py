"""Tests for health check, language toggle, i18n, sanitizing, cache and pages."""

from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.common import cache_service
from apps.common.i18n import STRINGS, translate
from apps.common.sanitize import clean_text


class HealthzTests(TestCase):
    def test_ok_without_database(self):
        with self.assertNumQueries(0):
            response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_head_allowed(self):
        self.assertEqual(self.client.head("/healthz/").status_code, 200)


class I18nTests(TestCase):
    def test_every_key_in_both_languages(self):
        for key, values in STRINGS.items():
            self.assertEqual(set(values), {"bn", "en"}, key)
            self.assertTrue(values["bn"].strip() and values["en"].strip(), key)

    def test_placeholders_match(self):
        import string

        for key, values in STRINGS.items():
            names = [{f for _, f, _, _ in string.Formatter().parse(values[lang]) if f} for lang in ("bn", "en")]
            self.assertEqual(names[0], names[1], key)

    def test_no_em_dash(self):
        for key, values in STRINGS.items():
            for text in values.values():
                self.assertNotIn(chr(0x2014), text, key)

    def test_bangla_digits_in_params(self):
        self.assertEqual(translate("countdown_hours", "bn", low=12, high=30), "১২ থেকে ৩০ ঘণ্টা বাকি")
        self.assertEqual(translate("countdown_hours", "en", low=12, high=30), "12 to 30 hours left")


class LanguageToggleTests(TestCase):
    def test_default_is_bangla(self):
        response = self.client.get("/")
        self.assertContains(response, '<html lang="bn">')
        self.assertContains(response, STRINGS["home_title"]["bn"])

    def test_toggle_sets_cookie_and_redirects(self):
        response = self.client.post(reverse("set_language"), {"lang": "en", "next": "/accounts/login/"})
        self.assertRedirects(response, "/accounts/login/", fetch_redirect_response=False)
        self.assertEqual(response.cookies[settings.FG_LANG_COOKIE].value, "en")
        page = self.client.get("/")
        self.assertContains(page, '<html lang="en">')
        self.assertContains(page, STRINGS["home_title"]["en"])

    def test_rejects_external_next(self):
        response = self.client.post(reverse("set_language"), {"lang": "en", "next": "https://evil.example/"})
        self.assertRedirects(response, "/", fetch_redirect_response=False)

    def test_ignores_unknown_language(self):
        response = self.client.post(reverse("set_language"), {"lang": "fr", "next": "/"})
        self.assertNotIn(settings.FG_LANG_COOKIE, response.cookies)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(reverse("set_language")).status_code, 405)

    def test_home_has_skip_link_and_toggle(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="#main"')
        self.assertContains(response, 'id="main"')
        self.assertContains(response, 'name="lang" value="en"')


class SanitizeTests(TestCase):
    def test_strips_html_and_controls(self):
        self.assertEqual(clean_text("<script>x</script> <b>টমেটো</b>\x00  ২০০"), "x টমেটো ২০০")

    def test_max_length(self):
        self.assertEqual(clean_text("a" * 50, max_length=10), "a" * 10)

    def test_empty(self):
        self.assertEqual(clean_text(None), "")


class CacheServiceTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_key_normalized_and_hashed(self):
        a = cache_service.make_key("q", ["  Tomato ", "কীভাবে  রাখব"])
        b = cache_service.make_key("q", ["tomato", "কীভাবে রাখব"])
        self.assertEqual(a, b)
        self.assertRegex(a, r"^fg:q:[0-9a-f]{64}$")

    def test_compute_called_once(self):
        compute = mock.Mock(return_value={"t": 25})
        for _ in range(2):
            self.assertEqual(cache_service.get_or_compute("w", ["dhaka"], 60, compute), {"t": 25})
        compute.assert_called_once()

    def test_none_not_cached(self):
        compute = mock.Mock(return_value=None)
        cache_service.get_or_compute("w", ["x"], 60, compute)
        cache_service.get_or_compute("w", ["x"], 60, compute)
        self.assertEqual(compute.call_count, 2)


class StyleguideTests(TestCase):
    def test_hidden_when_debug_off(self):
        self.assertEqual(self.client.get("/styleguide/").status_code, 404)

    @override_settings(DEBUG=True)
    def test_shows_both_languages_when_debug_on(self):
        response = self.client.get("/styleguide/")
        self.assertEqual(response.status_code, 200)
        for lang in ("bn", "en"):
            self.assertContains(response, f'<section lang="{lang}"')
            self.assertContains(response, STRINGS["risk_unsafe"][lang])
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, STRINGS["gauge_sr"]["en"].format(elapsed=6, low=43, high=55, risk="Safe"))


class AdminTests(TestCase):
    def test_admin_login_uses_jazzmin(self):
        response = self.client.get("/admin/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "jazzmin")
        self.assertContains(response, "FosholGhori")


class HomePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("seed_reference", verbosity=0)

    def test_hero_buttons_and_live_gauge(self):
        response = self.client.get("/")
        self.assertContains(response, 'href="/quick/"')
        self.assertContains(response, 'href="/accounts/register/"')
        self.assertContains(response, STRINGS["sample"]["bn"])
        # gauge text equivalent from the engine: red tomato, 6 h at 25 C, 43 to 55 h left
        self.assertContains(response, "আরও ৪৩ থেকে ৫৫ ঘণ্টা ভালো থাকতে পারে")

    def test_stats_are_sourced(self):
        response = self.client.get("/")
        self.assertContains(response, STRINGS["stat_loss_value"]["bn"])
        self.assertContains(response, settings.SOURCE_LINKS["loss_tbs"])
        self.assertContains(response, ">৭<")
        self.assertContains(response, ">৬৪<")
        self.assertContains(response, settings.SOURCE_LINKS["districts"])

    def test_trust_strip_and_footer(self):
        response = self.client.get("/")
        for name in ("FAO", "Open-Meteo", "BARI"):
            self.assertContains(response, name)
        self.assertContains(response, settings.SOURCE_LINKS["openmeteo_licence"])
        self.assertContains(response, STRINGS["disclaimer"]["bn"])
        self.assertContains(response, STRINGS["footer_licence"]["bn"])
        self.assertContains(response, 'name="lang" value="en"', count=2)
