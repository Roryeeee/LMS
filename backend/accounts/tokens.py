"""Our own session tokens: a short-lived signed access JWT and a rotating opaque refresh token."""
import hashlib
import secrets
from datetime import timedelta

import jwt
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import RefreshToken


def hash_token(t):
    return hashlib.sha256(t.encode()).hexdigest()


def issue_access(user):
    now = timezone.now()
    exp = now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)
    token = jwt.encode({"sub": str(user.pk), "roles": [user.profile.role], "type": "access",
                        "iat": int(now.timestamp()), "exp": int(exp.timestamp())},
                       settings.JWT_SIGNING_KEY, algorithm="HS256")
    return token, settings.ACCESS_TOKEN_MINUTES * 60


def decode_access(token):
    claims = jwt.decode(token, settings.JWT_SIGNING_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    if claims.get("type") != "access":
        raise jwt.InvalidTokenError("not an access token")
    return claims


def issue_refresh(user):
    raw = secrets.token_urlsafe(48)
    RefreshToken.objects.create(user=user, token_hash=hash_token(raw),
                                expires_at=timezone.now() + timedelta(days=settings.REFRESH_TOKEN_DAYS))
    return raw


def rotate(raw):
    """Swap a valid refresh token for a new one. Returns (user, new_raw) or None.
    Presenting an already-used token means it leaked, so every session of that user is ended."""
    with transaction.atomic():
        tok = RefreshToken.objects.select_for_update(of=("self",)).select_related("user__profile").filter(token_hash=hash_token(raw)).first()
        if not tok:
            return None
        now = timezone.now()
        if tok.revoked_at:
            revoke_all(tok.user)
            return None
        if tok.expires_at < now or not tok.user.is_active:
            return None
        tok.revoked_at = now
        tok.save(update_fields=["revoked_at"])
        return tok.user, issue_refresh(tok.user)


def revoke(raw):
    RefreshToken.objects.filter(token_hash=hash_token(raw), revoked_at__isnull=True).update(revoked_at=timezone.now())


def revoke_all(user):
    RefreshToken.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())
