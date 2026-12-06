import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, get_authorization_header

from .models import Profile

_jwk_client = None


def _client():
    global _jwk_client
    if _jwk_client is None:
        url = f"{settings.KEYCLOAK_URL}/realms/{settings.KEYCLOAK_REALM}/protocol/openid-connect/certs"
        _jwk_client = jwt.PyJWKClient(url, cache_keys=True)
    return _jwk_client


def decode_token(token):
    key = _client().get_signing_key_from_jwt(token).key
    issuer = settings.KEYCLOAK_ISSUER
    return jwt.decode(
        token, key, algorithms=["RS256"], audience=settings.KEYCLOAK_AUDIENCE,
        # In dev the issuer differs between browser and container hostnames, so it is only
        # enforced when KEYCLOAK_ISSUER is set (do this in production).
        issuer=issuer or None, options={"verify_iss": bool(issuer)},
    )


class KeycloakJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            return None
        try:
            claims = decode_token(parts[1].decode())
        except jwt.PyJWTError as exc:
            raise exceptions.AuthenticationFailed(f"Invalid token: {exc}")
        profile = self.get_or_create_profile(claims)
        return profile.user, claims

    @staticmethod
    def get_or_create_profile(claims):
        roles = claims.get("realm_access", {}).get("roles", [])
        role = Profile.Role.LIBRARIAN if "librarian" in roles else Profile.Role.MEMBER
        sub = claims["sub"]

        profile = Profile.objects.select_related("user").filter(keycloak_id=sub).first()
        if profile:
            if profile.role != role:
                profile.role = role
                profile.save(update_fields=["role"])
            return profile

        User = get_user_model()
        username = claims.get("preferred_username", sub)
        user = User.objects.filter(username=username).first()

        # The same person under a new Keycloak id (for example the realm was rebuilt): keep their
        # history and just adopt the new id, instead of creating a second Profile for the same User.
        existing = Profile.objects.select_related("user").filter(user=user).first() if user else None
        if existing:
            existing.keycloak_id, existing.role = sub, role
            existing.save(update_fields=["keycloak_id", "role"])
            return existing

        email = claims.get("email", "")
        if not user:
            user = User.objects.create(username=username, email=email, first_name=claims.get("given_name", ""),
                                       last_name=claims.get("family_name", ""))
        profile = Profile.objects.create(user=user, keycloak_id=sub, role=role)
        if email:
            from notifications.tasks import send_welcome_email
            send_welcome_email.delay(profile.id)
        return profile
