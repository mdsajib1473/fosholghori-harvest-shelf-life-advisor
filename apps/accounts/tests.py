"""Tests for registration, login and logout."""

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.common.i18n import STRINGS
from apps.lots.models import District

from .models import User


class AccountFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_reference", verbosity=0)
        cls.district = District.objects.get(name_en="Jashore")

    def register(self, **overrides):
        data = {
            "username": "rahim",
            "role": "farmer",
            "district": self.district.pk,
            "phone": "01712345678",
            "password1": "tomato-harvest-42",
            "password2": "tomato-harvest-42",
        }
        data.update(overrides)
        return self.client.post(reverse("accounts:register"), data)

    def test_register_page_in_bangla(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertContains(response, STRINGS["register_title"]["bn"])
        self.assertContains(response, "যশোর")

    def test_register_creates_user_and_logs_in(self):
        response = self.register()
        self.assertRedirects(response, "/lots/", fetch_redirect_response=False)  # farmers land on their lots
        user = User.objects.get(username="rahim")
        self.assertEqual(user.role, User.Role.FARMER)
        self.assertEqual(user.district, self.district)
        self.assertEqual(user.phone, "01712345678")
        self.assertIn("_auth_user_id", self.client.session)

    def test_register_buyer(self):
        self.register(role="buyer", username="karim")
        self.assertEqual(User.objects.get(username="karim").role, User.Role.BUYER)

    def test_invalid_phone_shows_inline_error(self):
        response = self.register(phone="12345")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, STRINGS["err_phone"]["bn"])
        self.assertContains(response, 'aria-invalid="true"')
        self.assertFalse(User.objects.filter(username="rahim").exists())

    def test_bangla_digit_phone_stored_in_ascii(self):
        self.register(phone="০১৭১২৩৪৫৬৭৮")
        self.assertEqual(User.objects.get(username="rahim").phone, "01712345678")

    def test_phone_required(self):
        response = self.register(phone="")
        self.assertContains(response, STRINGS["err_required"]["bn"])

    def test_username_html_stripped(self):
        self.register(username="<b>rahim</b>")
        self.assertTrue(User.objects.filter(username="rahim").exists())

    def test_login_and_logout(self):
        User.objects.create_user("rahim", password="tomato-harvest-42")
        response = self.client.post(reverse("accounts:login"), {"username": "rahim", "password": "tomato-harvest-42"})
        self.assertRedirects(response, "/lots/", fetch_redirect_response=False)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, "/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_error_message(self):
        response = self.client.post(reverse("accounts:login"), {"username": "nobody", "password": "x"})
        self.assertContains(response, STRINGS["login_error"]["bn"])

    def test_logout_requires_post(self):
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)


class LoginLimitTests(TestCase):
    """Failed logins are counted per username; past the limit even the right password is refused for a while."""

    def setUp(self):
        from django.core.cache import caches

        caches["throttle"].clear()
        User.objects.create_user("rahim", password="tomato-harvest-42")
        User.objects.create_user("karim", password="brinjal-harvest-42")

    def fail(self, url, username, times):
        for _ in range(times):
            self.client.post(url, {"username": username, "password": "wrong-password"})

    def test_right_password_refused_after_too_many_failures(self):
        from django.conf import settings

        url = reverse("accounts:login")
        self.fail(url, "rahim", settings.LOGIN_FAILURE_LIMIT)
        response = self.client.post(url, {"username": "Rahim", "password": "tomato-harvest-42"})
        self.assertContains(response, "অনেকবার ভুল লগইন")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_one_failure_less_still_logs_in(self):
        from django.conf import settings

        url = reverse("accounts:login")
        self.fail(url, "rahim", settings.LOGIN_FAILURE_LIMIT - 1)
        response = self.client.post(url, {"username": "rahim", "password": "tomato-harvest-42"})
        self.assertRedirects(response, "/lots/", fetch_redirect_response=False)

    def test_other_usernames_are_not_locked(self):
        from django.conf import settings

        url = reverse("accounts:login")
        self.fail(url, "rahim", settings.LOGIN_FAILURE_LIMIT)
        response = self.client.post(url, {"username": "karim", "password": "brinjal-harvest-42"})
        self.assertRedirects(response, "/lots/", fetch_redirect_response=False)

    def test_admin_login_is_limited_too(self):
        from django.conf import settings

        User.objects.create_superuser("owner", password="owner-pass-42")
        url = "/admin/login/"
        self.fail(url, "owner", settings.LOGIN_FAILURE_LIMIT)
        response = self.client.post(url, {"username": "owner", "password": "owner-pass-42"})
        self.assertContains(response, "Too many failed login attempts")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_flooding_other_usernames_does_not_lift_the_lock(self):
        from django.conf import settings

        from apps.common import throttle

        url = reverse("accounts:login")
        self.fail(url, "rahim", settings.LOGIN_FAILURE_LIMIT)
        # More distinct usernames than a default cache keeps (300). When the counters
        # shared that cache, the cull (lowest sorting third of keys) wiped this lock.
        for i in range(400):
            throttle.add_failure("login", f"zz{i:04d}", settings.LOGIN_FAILURE_WINDOW_MINUTES * 60)
        response = self.client.post(url, {"username": "rahim", "password": "tomato-harvest-42"})
        self.assertContains(response, "অনেকবার ভুল লগইন")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_lock_lifts_after_the_window(self):
        from datetime import timedelta
        from unittest import mock

        from django.conf import settings
        from django.utils import timezone

        url = reverse("accounts:login")
        self.fail(url, "rahim", settings.LOGIN_FAILURE_LIMIT)
        later = timezone.now() + timedelta(minutes=settings.LOGIN_FAILURE_WINDOW_MINUTES, seconds=1)
        with mock.patch("django.core.cache.backends.db.tz_now", return_value=later):
            response = self.client.post(url, {"username": "rahim", "password": "tomato-harvest-42"})
        self.assertRedirects(response, "/lots/", fetch_redirect_response=False)

    def test_unusual_usernames_give_short_safe_cache_keys(self):
        import warnings

        from django.core.cache import CacheKeyWarning

        from apps.common import throttle

        with warnings.catch_warnings():
            warnings.simplefilter("error", CacheKeyWarning)
            for name in ["has space", "tab\tand\nnewline", "ক" * 150, "x" * 400]:
                throttle.add_failure("login", name, 60)
                self.assertEqual(throttle.failures("login", name), 1)
        self.assertEqual(throttle.failures("login", "  HAS SPACE "), 1)
