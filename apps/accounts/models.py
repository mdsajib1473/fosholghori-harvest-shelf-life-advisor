"""User model with farmer and buyer roles."""

from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

bd_phone_validator = RegexValidator(
    regex=r"^01[3-9]\d{8}$",
    message="Enter an 11 digit Bangladeshi mobile number, for example 01712345678.",
)


class User(AbstractUser):
    """A farmer or a buyer. Staff accounts are for the owner only."""

    class Role(models.TextChoices):
        FARMER = "farmer", "Farmer"
        BUYER = "buyer", "Buyer"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.FARMER)
    district = models.ForeignKey("lots.District", on_delete=models.PROTECT, null=True, blank=True)
    phone = models.CharField(max_length=11, blank=True, validators=[bd_phone_validator])
