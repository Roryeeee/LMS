from decimal import Decimal
from django.conf import settings
from django.db import models


class Profile(models.Model):
    class Role(models.TextChoices):
        LIBRARIAN = "librarian"
        MEMBER = "member"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    must_change_password = models.BooleanField(default=False)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    phone = models.CharField(max_length=30, blank=True)
    max_active_loans = models.PositiveIntegerField(default=5)
    outstanding_fines = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    is_suspended = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email or self.user.username} ({self.role})"


class PasswordResetToken(models.Model):
    """One-time password reset link. Only a hash of the token is stored."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reset_tokens")
    email = models.EmailField()
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class RefreshToken(models.Model):
    """Opaque, rotating refresh token. Only a hash is stored."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="refresh_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Payment(models.Model):
    """A fine payment taken at a desk, or a fine waived by a librarian (kind=waiver, with a reason)."""
    class Kind(models.TextChoices):
        PAYMENT = "payment"
        WAIVER = "waiver"

    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.PAYMENT)
    reason = models.CharField(max_length=200, blank=True)
    member = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    received_by = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="payments_received")
    created_at = models.DateTimeField(auto_now_add=True)
