"""Tests for health check, language toggle, i18n, sanitizing, cache and pages."""

import re
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape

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


class LogoTests(TestCase):
    """The new logo and favicons are linked and the files exist."""

    FILES = ("img/logo-80.png", "img/favicon.ico", "img/apple-touch-icon.png", "img/icon-192.png", "img/icon-512.png")

    def test_logo_files_resolve(self):
        from django.contrib.staticfiles import finders

        for name in self.FILES + ("img/fosholghori-logo-source.png",):
            self.assertIsNotNone(finders.find(name), name)

    def test_base_links_favicons_and_nav_logo(self):
        for lang in ("bn", "en"):
            self.client.cookies[settings.FG_LANG_COOKIE] = lang
            response = self.client.get("/")
            self.assertContains(response, 'rel="icon" href="/static/img/favicon.ico"')
            self.assertContains(response, 'rel="apple-touch-icon" href="/static/img/apple-touch-icon.png"')
            self.assertContains(response, f'alt="{STRINGS["logo_alt"][lang]}" width="40" height="40"')
            self.assertContains(response, STRINGS["site_name"][lang])
            self.assertNotContains(response, "logo.svg")

    def test_admin_login_uses_new_logo(self):
        response = self.client.get("/admin/login/")
        self.assertContains(response, "/static/img/logo-80.png")
        self.assertContains(response, "/static/img/icon-192.png")
        self.assertNotContains(response, "logo.svg")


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

    def test_evidence_band_and_footer(self):
        response = self.client.get("/")
        for name in ("FAO", "BARI", "BARC", "Bangladesh Agricultural University", "Open-Meteo"):
            self.assertContains(response, f"<li>{name}</li>")
        for key in ("loss_bau_fe", "loss_bau_ds", "fao_151", "fao_152", "openmeteo_licence"):
            self.assertContains(response, settings.SOURCE_LINKS[key])
        self.assertContains(response, STRINGS["disclaimer"]["bn"])
        self.assertContains(response, STRINGS["footer_licence"]["bn"])
        self.assertContains(response, 'name="lang" value="en"', count=2)

    def test_both_loss_ranges_shown_separately_with_sources(self):
        response = self.client.get("/")
        self.assertContains(response, STRINGS["stat_loss_value"]["bn"])
        self.assertContains(response, STRINGS["stat_bau_value"]["bn"])
        self.assertContains(response, STRINGS["stat_bau_source"]["bn"])
        self.assertContains(response, STRINGS["stat_ranges_note"]["bn"])
        self.assertContains(response, settings.SOURCE_LINKS["loss_bau_fe"])

    def test_tabs_readable_without_javascript(self):
        html = self.client.get("/").content.decode()
        self.assertRegex(html, r'role="tablist"[^>]*data-tablist hidden')
        for name in ("shelf", "plan", "board", "advice"):
            self.assertIn(f'role="tab" id="tab-{name}" aria-controls="panel-{name}"', html)
            panel = re.search(rf'<section id="panel-{name}"[^>]*>', html).group(0)
            self.assertNotIn("hidden", panel)
            self.assertIn(f'aria-labelledby="panel-{name}-heading"', panel)
            self.assertIn(f'id="panel-{name}-heading"', html)

    def test_tab_previews_come_from_the_engine(self):
        from apps.common.views import preview_board, preview_plan

        response = self.client.get("/")
        plan = preview_plan("bn")
        self.assertEqual(len(plan["rows"]), 3)
        for row in plan["rows"]:
            self.assertContains(response, STRINGS["preview_plan_net"]["bn"].format(net=row["net"]))
        self.assertContains(response, STRINGS["lot_summary"]["bn"].format(qty="৩০০", district="যশোর"))
        self.assertGreater(preview_board()["high_h"], 0)
        self.assertContains(response, STRINGS["preview_advice_docs"]["bn"].format(n="৮"))

    def test_photos_have_size_alt_and_lazy_loading(self):
        from apps.common.home_media import PHOTOS

        for lang in ("bn", "en"):
            self.client.cookies[settings.FG_LANG_COOKIE] = lang
            html = self.client.get("/").content.decode()
            for name, photo in PHOTOS.items():
                tag = re.search(rf'<img src="/static/img/home/{re.escape(photo.file)}"[^>]*>', html).group(0)
                self.assertIn(f'alt="{STRINGS[photo.alt_key][lang]}"', tag)
                self.assertIn(f'width="{photo.width}" height="{photo.height}"', tag)
                self.assertIn('loading="eager" fetchpriority="high"' if name == "tomatoes" else 'loading="lazy"', tag)
                self.assertIn(photo.licence_url, html)
                self.assertIn(photo.source_url, html)

    def test_photo_files_match_registry(self):
        from django.contrib.staticfiles import finders

        from apps.common.home_media import PHOTOS

        for photo in PHOTOS.values():
            path = finders.find(f"img/home/{photo.file}")
            self.assertIsNotNone(path, photo.file)
            with open(path, "rb") as handle:
                self.assertEqual(handle.read(3), b"\xff\xd8\xff")

    @override_settings(HOME_MEDIA_CDN="https://cdn.example.test/home")
    def test_cdn_photos_fall_back_to_local(self):
        html = self.client.get("/").content.decode()
        self.assertIn(
            '<img src="https://cdn.example.test/home/tomatoes.jpg" data-fallback="/static/img/home/tomatoes.jpg" '
            'onerror="this.onerror=null;this.src=this.dataset.fallback"',
            html,
        )

    def test_english_home(self):
        self.client.cookies[settings.FG_LANG_COOKIE] = "en"
        response = self.client.get("/")
        for key in ("home_title", "tabs_title", "aud_farmer_title", "aud_buyer_title", "evidence_title", "faq_title", "cta_title", "stat_bau_value"):
            self.assertContains(response, escape(STRINGS[key]["en"]))
        self.assertContains(response, "<details class=\"group\">", count=5)
