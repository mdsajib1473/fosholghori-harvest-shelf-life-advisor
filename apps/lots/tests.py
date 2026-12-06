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
