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


class TypeAndColourTests(TestCase):
    """Self-hosted interface fonts, the display font preload, and amber kept for Tight only."""

    def test_font_files_resolve_and_only_display_font_is_preloaded(self):
        from django.contrib.staticfiles import finders

        for name in ("vendor/fonts/anek-bangla-wght.woff2", "vendor/fonts/hind-siliguri-400.woff2"):
            self.assertIsNotNone(finders.find(name), name)
        response = self.client.get("/")
        preloads = re.findall(r'<link rel="preload" href="([^"]+)" as="font"', response.content.decode())
        self.assertEqual(preloads, ["/static/vendor/fonts/anek-bangla-wght.woff2"])
        self.assertNotContains(response, "fonts.googleapis.com")

    def test_amber_only_marks_the_tight_state(self):
        templates = settings.BASE_DIR / "templates"
        # The risk badge and gauge draw the Tight state; the styleguide shows the swatch;
        # warning alerts and the weather fallback label use an amber border or icon.
        allowed = {"risk_badge.html", "shelf_gauge.html", "styleguide.html", "alert.html", "_shelf_life.html"}
        offenders = [p.name for p in templates.rglob("*.html") if p.name not in allowed and "amber" in p.read_text(encoding="utf-8")]
        self.assertEqual(offenders, [])


class GaugeTests(TestCase):
    """The likely spoilage window is red (unsafe) in every risk state."""

    def test_window_and_legend_are_unsafe_red_for_every_band(self):
        from django.template import Context, Template

        for band in ("safe", "tight", "unsafe"):
            html = Template("{% load ui %}{% shelf_gauge 6 20 40 band %}").render(Context({"band": band, "lang": "en"}))
            self.assertEqual(len(re.findall(r'class="gauge-window[^"]*text-unsafe', html)), 2, band)
            self.assertIn(STRINGS["gauge_range"]["en"], html)
            self.assertNotIn("text-safe", html)
            self.assertNotIn("text-amber", html)

    def test_ticks_every_12_hours_with_at_most_four_labels(self):
        from django.template import Context, Template

        for elapsed, low, high in ((6, 62, 82), (6, 480, 586), (2, 3, 5)):
            ctx = Template("{% load ui %}{% shelf_gauge e lo hi 'safe' %}").render(Context({"e": elapsed, "lo": low, "hi": high, "lang": "en"}))
            ticks = re.findall(r'class="absolute top-0 h-1.5 w-px bg-muted"', ctx)
            self.assertEqual(len(ticks), int((elapsed + high) // 12) + 1)
            labels = re.findall(r'class="num absolute top-2[^"]*"[^>]*>([^<]+)<', ctx)
            self.assertLessEqual(len(labels), 4)
            self.assertEqual(labels[0], "0 h")
            self.assertIn(STRINGS["gauge_now"]["en"], ctx)


class HomePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("seed_reference", verbosity=0)

    def test_hero_has_buttons_and_photo_but_no_gauge_card(self):
        html = self.client.get("/").content.decode()
        hero = re.search(r'<section aria-labelledby="hero-heading".*?</section>', html, re.S).group(0)
        self.assertIn('href="/quick/"', hero)
        self.assertIn('href="/accounts/register/"', hero)
        self.assertIn("/static/img/home/tomatoes.jpg", hero)
        self.assertNotIn("<figure", hero)
        self.assertNotIn(STRINGS["sample"]["bn"], hero)
        # The engine sample stays in the shelf life tab preview: red tomato, 6 h at 25°C.
        self.assertIn(STRINGS["home_hero_gauge_caption"]["bn"].format(hours="৬"), html)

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
        self.assertContains(response, 'name="lang" value="en"', count=2)
        html = response.content.decode()
        docs = re.search(r"<details[^>]*>\s*<summary[^>]*><span>([^<]*)</span>", html.split('id="evidence-heading"')[1]).group(1)
        self.assertEqual(docs, STRINGS["evidence_docs_count"]["bn"].format(n="৮"))

    def test_footer_on_every_page_keeps_credits_reachable(self):
        from apps.common.home_media import PHOTOS

        for path in ("/", "/quick/", "/accounts/login/", "/accounts/register/"):
            html = self.client.get(path).content.decode()
            footer = re.search(r"<footer.*</footer>", html, re.S).group(0)
            # Weather attribution is visible, outside the disclosure.
            visible = footer.split("<details")[0]
            self.assertIn(settings.SOURCE_LINKS["openmeteo"], visible)
            self.assertIn(settings.SOURCE_LINKS["openmeteo_licence"], visible)
            self.assertIn(STRINGS["footer_copyright"]["bn"], visible)
            credits = footer.split("<details")[1]
            self.assertIn(STRINGS["footer_credits"]["bn"], credits)
            for photo in PHOTOS.values():
                self.assertIn(photo.source_url, credits, path)
                self.assertIn(photo.licence_url, credits, path)
            for key in ("fao_151", "fao_152", "loss_tbs", "loss_bau_fe", "loss_bau_ds", "districts"):
                self.assertIn(settings.SOURCE_LINKS[key], credits)
            self.assertNotIn(STRINGS["disclaimer"]["bn"], footer)

    def test_footer_links_follow_the_role(self):
        from apps.accounts.models import User

        html = self.client.get("/").content.decode()
        footer = re.search(r"<footer.*</footer>", html, re.S).group(0)
        self.assertIn('href="/accounts/login/"', footer)
        farmer = User.objects.create_user("f1", password="x-pass-123", role="farmer")
        self.client.force_login(farmer)
        footer = re.search(r"<footer.*</footer>", self.client.get("/").content.decode(), re.S).group(0)
        self.assertIn(STRINGS["nav_lots"]["bn"], footer)
        self.assertNotIn('href="/accounts/login/"', footer)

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


def jpeg_size(data: bytes) -> tuple[int, int]:
    """Width and height from a JPEG's first SOF marker (no image library needed)."""
    i = 2
    while i < len(data):
        marker, length = data[i + 1], int.from_bytes(data[i + 2 : i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[i + 7 : i + 9], "big"), int.from_bytes(data[i + 5 : i + 7], "big")
        i += 2 + length
    raise ValueError("no SOF marker")


class CropPhotoTests(TestCase):
    """One credited Commons photo per crop profile, shown on the quick check, the lot page and the board."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("seed_reference", verbosity=0)

    def test_every_crop_has_a_real_photo_with_its_size_and_alt(self):
        from django.contrib.staticfiles import finders

        from apps.common.home_media import CROP_PHOTOS
        from apps.lots.models import Crop

        self.assertEqual(set(CROP_PHOTOS), set(Crop.objects.values_list("slug", flat=True)))
        for slug, photo in CROP_PHOTOS.items():
            path = finders.find(f"img/crops/{photo.file}")
            self.assertIsNotNone(path, slug)
            with open(path, "rb") as handle:
                data = handle.read()
            self.assertEqual(data[:3], b"\xff\xd8\xff", slug)
            self.assertEqual(jpeg_size(data), (photo.width, photo.height), slug)
            self.assertEqual(photo.width, 960, slug)
            for lang in ("bn", "en"):
                self.assertTrue(STRINGS[photo.alt_key][lang], slug)
            self.assertTrue(photo.source_url.startswith("https://commons.wikimedia.org/wiki/File:"), slug)

    def test_quick_form_has_every_photo_lazy_and_hidden_until_chosen(self):
        html = self.client.get("/quick/").content.decode()
        photos = re.findall(r'<img [^>]*class="crop-photo crop-photo--[^"]*"[^>]*>', html)
        self.assertEqual(len(photos), 7)
        for tag in photos:
            self.assertIn('loading="lazy"', tag)
            self.assertIn("aspect-[4/3]", tag)
            self.assertIn("rounded-photo", tag)
        self.assertIn(f'alt="{STRINGS["photo_crop_banana"]["bn"]}"', html)

    def test_credits_in_footer_once_each(self):
        html = self.client.get("/quick/").content.decode()
        for page in ("Brassica_oleracea_2011_G1.jpg", "Cauliflower2.jpg", "Papaya_1_Bangladesh_.jpg"):
            self.assertEqual(html.count(f"https://commons.wikimedia.org/wiki/File:{page}"), 1, page)
        # The red tomato and brinjal files are also home photos: credited once.
        self.assertEqual(html.count("https://commons.wikimedia.org/wiki/File:Bangladeshi_Tomato.jpg"), 1)
        self.assertEqual(html.count("https://commons.wikimedia.org/wiki/File:Brinjal_of_Bangladesh_(1).jpg"), 1)
        # The night photo it replaced is gone.
        self.assertNotIn("Cauliflower_Dhaka.jpg", html)

    def test_bangla_credit_titles_are_marked_bn(self):
        html = self.client.get("/quick/").content.decode()
        self.assertIn('lang="bn">সবরী কলা</a>', html)
        self.assertIn('lang="bn">কাঁচা টমেটো</a>', html)
        self.assertIn('lang="en">Bangladeshi Tomato</a>', html)

    @override_settings(CROP_MEDIA_CDN="https://cdn.example.test/crops")
    def test_cdn_with_local_fallback(self):
        self.client.cookies[settings.FG_LANG_COOKIE] = "en"
        html = self.client.get("/quick/").content.decode()
        self.assertIn(
            '<img src="https://cdn.example.test/crops/papaya.jpg" data-fallback="/static/img/crops/papaya.jpg" '
            'onerror="this.onerror=null;this.src=this.dataset.fallback" alt="Three green papayas hanging on the tree"',
            html,
        )
