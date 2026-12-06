from decimal import Decimal
from django.db import models
from django.db.models import Q


class BorrowRecord(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active"
        OVERDUE = "overdue"
        RETURNED = "returned"

    copy = models.ForeignKey("catalog.BookCopy", on_delete=models.PROTECT, related_name="loans")
    member = models.ForeignKey("accounts.Profile", on_delete=models.PROTECT, related_name="loans")
    issued_by = models.ForeignKey("accounts.Profile", on_delete=models.PROTECT, related_name="issued_loans")
    borrowed_at = models.DateTimeField()
    due_date = models.DateTimeField()
    returned_at = models.DateTimeField(null=True, blank=True)
    fine_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    overdue_notified_at = models.DateTimeField(null=True, blank=True)
    renewal_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["copy"], condition=Q(returned_at__isnull=True), name="one_open_loan_per_copy"
            )
        ]
        indexes = [models.Index(fields=["status", "due_date"])]


class Reservation(models.Model):
    """A member's request to hold a book. A librarian approves it, which reserves one specific copy."""

    class Status(models.TextChoices):
        PENDING = "pending"
        APPROVED = "approved"      # a copy is on hold for the member
        COLLECTED = "collected"    # the member borrowed the held copy
        REJECTED = "rejected"
        CANCELLED = "cancelled"
        EXPIRED = "expired"        # the hold was not collected in time

    ACTIVE = ("pending", "approved")

    book = models.ForeignKey("catalog.Book", on_delete=models.CASCADE, related_name="reservations")
    member = models.ForeignKey("accounts.Profile", on_delete=models.PROTECT, related_name="reservations")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    copy = models.ForeignKey("catalog.BookCopy", null=True, blank=True, on_delete=models.SET_NULL, related_name="reservations")
    loan = models.OneToOneField(BorrowRecord, null=True, blank=True, on_delete=models.SET_NULL, related_name="reservation")
    requested_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey("accounts.Profile", null=True, blank=True, on_delete=models.SET_NULL, related_name="decided_reservations")
    expires_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["member", "book"], condition=Q(status__in=["pending", "approved"]),
                                    name="one_active_reservation_per_member_book"),
            models.UniqueConstraint(fields=["copy"], condition=Q(status="approved"), name="one_approved_reservation_per_copy"),
        ]
        indexes = [models.Index(fields=["status", "expires_at"], name="res_status_expires_idx")]
