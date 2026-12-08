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
