"""
Hardening checks (AGENT.md rules 22 to 24): error pages without details,
CSRF enforcement, production settings and the secret key guard.
"""

import json
import os
import subprocess
import sys

from django.conf import settings
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import path

from apps.accounts.models import User
from apps.common.i18n import STRINGS


def boom(request):
    """A view that always fails, to exercise the 500 page."""
    raise RuntimeError("secret detail that must not leak")


urlpatterns = [path("boom/", boom)]

PROD_SETTINGS_PROBE = """
import json, django
from django.conf import settings
django.setup()
print(json.dumps({
    "debug": settings.DEBUG,
    "ssl_redirect": settings.SECURE_SSL_REDIRECT,
    "proxy": list(settings.SECURE_PROXY_SSL_HEADER),
    "exempt": settings.SECURE_REDIRECT_EXEMPT,
    "session_secure": settings.SESSION_COOKIE_SECURE,
    "csrf_secure": settings.CSRF_COOKIE_SECURE,
    "hsts": settings.SECURE_HSTS_SECONDS,
    "hosts": settings.ALLOWED_HOSTS,
    "origins": settings.CSRF_TRUSTED_ORIGINS,
    "frame": settings.X_FRAME_OPTIONS,
}))
"""


def run_settings(env: dict) -> subprocess.CompletedProcess:
    """Import config.settings in a fresh process with only the given variables (no .env values override them)."""
    base = {k: v for k, v in os.environ.items() if not k.startswith(("DJANGO_", "DEBUG", "ALLOWED_", "CSRF_", "RENDER_"))}
    base.update({"DJANGO_SETTINGS_MODULE": "config.settings", "DATABASE_URL": "sqlite:///unused.sqlite3", **env})
    return subprocess.run([sys.executable, "-c", PROD_SETTINGS_PROBE], cwd=settings.BASE_DIR, env=base, capture_output=True, text=True, timeout=60)


class ErrorPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)

    def test_404_page_in_bangla_without_details(self):
        response = self.client.get("/lots/999999/")
        self.assertEqual(response.status_code, 302)  # login first
        self.client.force_login(User.objects.create_user("f", password="x", role=User.Role.FARMER))
        response = self.client.get("/lots/999999/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, STRINGS["err404_title"]["bn"], status_code=404)
        self.assertNotContains(response, "Traceback", status_code=404)
        self.assertNotContains(response, "Lot matching query", status_code=404)

    def test_403_page_shows_translated_reason(self):
        self.client.force_login(User.objects.create_user("b", password="x", role=User.Role.BUYER))
        response = self.client.get("/lots/")
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, STRINGS["err403_title"]["bn"], status_code=403)

    @override_settings(ROOT_URLCONF="apps.common.test_hardening")
    def test_500_page_without_details(self):
        client = Client(raise_request_exception=False)
        response = client.get("/boom/")
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "সার্ভারে সমস্যা হয়েছে", status_code=500)
        self.assertContains(response, "Something went wrong on the server", status_code=500)
        for leak in ("secret detail", "Traceback", "RuntimeError"):
            self.assertNotContains(response, leak, status_code=500)


class CsrfTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)

    def test_post_without_token_refused(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(User.objects.create_user("f", password="x", role=User.Role.FARMER))
        self.assertEqual(client.post("/lots/new/", {"quantity_kg": "10"}).status_code, 403)
        self.assertEqual(client.post("/lang/", {"lang": "en"}).status_code, 403)

    def test_pages_carry_token_for_htmx(self):
        response = Client(enforce_csrf_checks=True).get("/quick/")
        self.assertContains(response, 'hx-headers=\'{"X-CSRFToken": "')


class ProductionSettingsTests(TestCase):
    def test_refuses_to_boot_without_secret_key(self):
        result = run_settings({"DEBUG": "false", "DJANGO_SECRET_KEY": ""})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY must be set", result.stderr)

    def test_render_settings(self):
        result = run_settings(
            {"DEBUG": "false", "DJANGO_SECRET_KEY": "x" * 50, "ALLOWED_HOSTS": "fosholghori.example", "RENDER_EXTERNAL_HOSTNAME": "fg.onrender.com"}
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        values = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertFalse(values["debug"])
        self.assertTrue(values["ssl_redirect"])
        self.assertEqual(values["proxy"], ["HTTP_X_FORWARDED_PROTO", "https"])
        self.assertEqual(values["exempt"], [r"^healthz/$"])
        self.assertTrue(values["session_secure"] and values["csrf_secure"])
        self.assertGreaterEqual(values["hsts"], 31536000)
        self.assertEqual(values["hosts"], ["fosholghori.example", "fg.onrender.com"])
        self.assertIn("https://fg.onrender.com", values["origins"])
        self.assertEqual(values["frame"], "DENY")

    def test_debug_off_by_default(self):
        result = run_settings({"DJANGO_SECRET_KEY": "x" * 50, "DEBUG": ""})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads(result.stdout.strip().splitlines()[-1])["debug"])
