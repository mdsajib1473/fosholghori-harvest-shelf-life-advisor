"""
Create or refresh the demo farmer, demo buyer and sample lots.

Run by hand only (never from build.sh). Safe to rerun: it replaces only the
demo accounts' sample data. Needs seed_reference to have run first.
"""

from django.core.management.base import BaseCommand

from apps.accounts.demo import SAMPLE_LOTS, ensure_demo_data


class Command(BaseCommand):
    """Seed demo accounts and fresh sample lots."""

    help = "Create or refresh the demo farmer, demo buyer and sample lots (labelled sample)."

    def handle(self, *args, **options) -> None:
        """Always refresh, so harvest times start from now."""
        farmer, buyer, _ = ensure_demo_data(force=True)
        self.stdout.write(self.style.SUCCESS(f"Demo users {farmer.username} and {buyer.username} ready with {len(SAMPLE_LOTS)} sample lots."))
