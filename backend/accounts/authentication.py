import jwt
from django.contrib.auth import get_user_model
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, get_authorization_header

from .tokens import decode_access


class JWTAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return "Bearer"  # makes DRF answer 401 (not 403), which is what triggers the frontend's token refresh

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            return None
        try:
            claims = decode_access(parts[1].decode())
        except jwt.PyJWTError as exc:
            raise exceptions.AuthenticationFailed(f"Invalid token: {exc}")
        user = get_user_model().objects.select_related("profile").filter(pk=claims["sub"], is_active=True).first()
        if not user or not hasattr(user, "profile"):
            raise exceptions.AuthenticationFailed("Unknown account.")
        return user, claims
