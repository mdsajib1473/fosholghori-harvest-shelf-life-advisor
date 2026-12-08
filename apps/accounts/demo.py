"""
Demo accounts and sample lots (F10). Everything here is labelled sample.

The demo farmer and buyer have unusable passwords: they can only be entered
through the one-click demo login, which exists only when DEMO_MODE is on.
Harvest times are relative to now. When the sample lots have aged more than
REFRESH_AFTER_HOURS past their intended age, they are recreated, so nothing
is expired whenever the demo is opened.
"""

from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.lots.models import Crop, District, Lot, StorageCondition
from apps.market.models import BuyRequest

from .models import User

DEMO_FARMER = "demo_farmer"
DEMO_BUYER = "demo_buyer"
REFRESH_AFTER_HOURS = 12

# username: (role, district, sample phone)
DEMO_USERS = {
    DEMO_FARMER: (User.Role.FARMER, "Dhaka", "01700000001"),
    DEMO_BUYER: (User.Role.BUYER, "Dhaka", "01700000002"),
}

# crop slug, kg, hours since harvest, district, storage, status
SAMPLE_LOTS = (
    ("tomato-red", 200, 3, "Dhaka", StorageCondition.SHADE, Lot.Status.LISTED),
    ("brinjal", 120, 18, "Gazipur", StorageCondition.SHADE, Lot.Status.LISTED),
    ("banana", 300, 6, "Narsingdi", StorageCondition.SHADE, Lot.Status.LISTED),
    ("cauliflower", 80, 1, "Dhaka", StorageCondition.SHADE, Lot.Status.DRAFT),
)


def demo_user(username: str) -> User:
    """Create or update one demo user with an unusable password."""
    role, district, phone = DEMO_USERS[username]
    user, _ = User.objects.get_or_create(username=username, defaults={"role": role})
    user.role = role
    user.district = District.objects.get(name_en=district)
    user.phone = phone
    user.set_unusable_password()
    user.save()
    return user


def is_stale(farmer: User, now) -> bool:
    """True when sample lots are missing or older than intended by more than REFRESH_AFTER_HOURS."""
    lots = list(Lot.objects.filter(farmer=farmer, is_sample=True).select_related("crop"))
    if len(lots) != len(SAMPLE_LOTS):
        return True
    intended = {slug: hours for slug, _, hours, *_ in SAMPLE_LOTS}
    return any(now - lot.harvested_at > timedelta(hours=intended.get(lot.crop.slug, 0) + REFRESH_AFTER_HOURS) for lot in lots)


def ensure_demo_data(force: bool = False) -> tuple[User, User, bool]:
    """
    Make sure both demo users exist and the sample lots are fresh. Safe to
    run again: only the demo farmer's sample lots (and requests on them) and
    the demo buyer's sample requests are replaced. Returns (farmer, buyer, refreshed).
    """
    now = timezone.now()
    with transaction.atomic():
        farmer, buyer = demo_user(DEMO_FARMER), demo_user(DEMO_BUYER)
        if not force and not is_stale(farmer, now):
            return farmer, buyer, False
        Lot.objects.filter(farmer=farmer, is_sample=True).delete()
        BuyRequest.objects.filter(buyer=buyer, is_sample=True).delete()
        created = {}
        for slug, kg, hours, district, storage, status in SAMPLE_LOTS:
            created[slug] = Lot.objects.create(
                farmer=farmer,
                crop=Crop.objects.get(slug=slug),
                quantity_kg=Decimal(kg),
                harvested_at=(now - timedelta(hours=hours)).replace(second=0, microsecond=0),
                district=District.objects.get(name_en=district),
                storage_condition=storage,
                status=status,
                is_sample=True,
            )
        BuyRequest.objects.create(
            lot=created["banana"], buyer=buyer, quantity_kg=Decimal(100), offered_price=Decimal(30), message="Sample request", is_sample=True
        )
    return farmer, buyer, True
