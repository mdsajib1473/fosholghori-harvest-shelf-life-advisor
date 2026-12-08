"""Buyer requests for listed lots."""

from django.db import models


class BuyRequest(models.Model):
    """A buyer's offer for a listed lot. Contact details are shared only once it is accepted."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    lot = models.ForeignKey("lots.Lot", on_delete=models.CASCADE, related_name="buy_requests")
    buyer = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="buy_requests")
    quantity_kg = models.DecimalField(max_digits=9, decimal_places=1)
    offered_price = models.DecimalField(max_digits=8, decimal_places=2, help_text="Taka per kg")
    message = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    is_sample = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["lot", "buyer"], condition=models.Q(status="pending"), name="one_pending_request_per_buyer_and_lot"
            )
        ]

    def __str__(self) -> str:
        """Lot, buyer and status, used by the admin."""
        return f"{self.lot} <- {self.buyer} ({self.status})"
