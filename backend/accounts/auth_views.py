"""Our own login/sign-up/password endpoints. Keycloak stays the identity store; the browser never talks to it."""
import hashlib
import secrets
from datetime import timedelta

import jwt
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from notifications.tasks import send_password_reset_email
from . import keycloak_admin as kc
from .authentication import KeycloakJWTAuthentication, decode_token
from .models import PasswordResetToken
from .serializers import (ChangePasswordSerializer, FirstPasswordSerializer, ForgotSerializer, LoginSerializer,
                          ProfileSerializer, RegisterSerializer, ResetSerializer)

GENERIC_LOGIN_ERROR = "Email or password is incorrect."
UNAVAILABLE = "Sign-in is unavailable right now. Please try again in a moment."


def user_payload(profile, claims):
    roles = claims.get("realm_access", {}).get("roles", [])
    return {**ProfileSerializer(profile).data, "roles": [r for r in roles if r in ("librarian", "member")]}


def session_response(tokens, code=status.HTTP_200_OK):
    """Turn a Keycloak token response into our JSON + httpOnly refresh cookie."""
    claims = decode_token(tokens["access_token"])
    profile = KeycloakJWTAuthentication.get_or_create_profile(claims)
    resp = Response({"access_token": tokens["access_token"], "expires_in": tokens["expires_in"],
                     "user": user_payload(profile, claims)}, status=code)
    resp.set_cookie(settings.REFRESH_COOKIE_NAME, tokens["refresh_token"], max_age=tokens.get("refresh_expires_in") or None,
                    httponly=True, samesite="Strict", secure=not settings.DEBUG, path="/api/auth/")
    return resp


def clear_cookie(resp):
    resp.delete_cookie(settings.REFRESH_COOKIE_NAME, path="/api/auth/", samesite="Strict")
    return resp


def fail(detail, http_status, **extra):
    return Response({"detail": detail, **extra}, status=http_status)


class AuthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def handle_exception(self, exc):
        if isinstance(exc, (kc.KeycloakError, jwt.PyJWTError)):
            return fail(UNAVAILABLE, status.HTTP_502_BAD_GATEWAY)
        return super().handle_exception(exc)


def hash_token(t):
    return hashlib.sha256(t.encode()).hexdigest()


class LoginView(AuthView):
    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        email = s.validated_data["email"].lower()
        try:
            tokens = kc.password_grant(email, s.validated_data["password"])
        except kc.KeycloakError as e:
            if e.not_fully_set_up:  # only reported by Keycloak after the password was correct
                return fail("You need to choose a new password before signing in.", status.HTTP_409_CONFLICT,
                            code="password_change_required")
            if e.status in (400, 401):
                return fail(GENERIC_LOGIN_ERROR, status.HTTP_401_UNAUTHORIZED)
            raise
        return session_response(tokens)


class FirstPasswordView(AuthView):
    """Staff with an emailed temporary password choose their own on first sign-in."""

    def post(self, request):
        s = FirstPasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        email, temp, new = s.validated_data["email"].lower(), s.validated_data["temp_password"], s.validated_data["new_password"]
        try:
            kc.password_grant(email, temp)
            return fail("This account does not need a new password.", status.HTTP_400_BAD_REQUEST)
        except kc.KeycloakError as e:
            if not e.not_fully_set_up:
                if e.status in (400, 401):
                    return fail("The temporary password is incorrect.", status.HTTP_401_UNAUTHORIZED)
                raise
        user = kc.find_user(email)
        if not user:
            return fail("The temporary password is incorrect.", status.HTTP_401_UNAUTHORIZED)
        try:
            kc.set_password(user["id"], new, temporary=False)
        except kc.KeycloakError as e:
            if e.status == 400:
                return fail(e.description or "That password is not allowed.", status.HTTP_400_BAD_REQUEST)
            raise
        kc.clear_required_actions(user["id"])
        return session_response(kc.password_grant(email, new))


class RefreshView(AuthView):
    def post(self, request):
        rt = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not rt:
            return fail("Not signed in.", status.HTTP_401_UNAUTHORIZED)
        try:
            tokens = kc.refresh_grant(rt)
        except kc.KeycloakError as e:
            if e.status in (400, 401):
                return clear_cookie(fail("Your session has ended.", status.HTTP_401_UNAUTHORIZED))
            raise
        return session_response(tokens)


class LogoutView(AuthView):
    def post(self, request):
        rt = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if rt:
            try:
                kc.revoke(rt)
            except Exception:  # best effort: the cookie is cleared regardless
                pass
        return clear_cookie(Response(status=status.HTTP_204_NO_CONTENT))


class RegisterView(AuthView):
    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        email = d["email"].lower()
        try:
            kc.create_user(email, d["first_name"], d["last_name"], d["password"], role="member", temporary=False)
        except kc.KeycloakError as e:
            if e.status == 409:
                return fail("An account with this email already exists.", status.HTTP_409_CONFLICT)
            if e.status == 400:
                return fail(e.description or "That password is not allowed.", status.HTTP_400_BAD_REQUEST)
            raise
        return session_response(kc.password_grant(email, d["password"]), status.HTTP_201_CREATED)


class ForgotView(AuthView):
    """Always answers 200 so it cannot be used to discover which emails have accounts."""

    def post(self, request):
        s = ForgotSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        email = s.validated_data["email"].lower()
        user = kc.find_user(email)
        if user:
            token = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                keycloak_id=user["id"], email=email, token_hash=hash_token(token),
                expires_at=timezone.now() + timedelta(minutes=settings.PASSWORD_RESET_TTL_MINUTES))
            send_password_reset_email.delay(email, user.get("firstName", ""), token)
        return Response({"detail": "If that email has an account, a reset link is on its way."})


class ResetView(AuthView):
    def post(self, request):
        s = ResetSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        invalid = fail("This link is invalid or has expired.", status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            tok = PasswordResetToken.objects.select_for_update().filter(token_hash=hash_token(s.validated_data["token"])).first()
            if not tok or tok.used_at or tok.expires_at < timezone.now():
                return invalid
            try:
                kc.set_password(tok.keycloak_id, s.validated_data["new_password"], temporary=False)
            except kc.KeycloakError as e:
                if e.status == 400:
                    return fail(e.description or "That password is not allowed.", status.HTTP_400_BAD_REQUEST)
                raise
            now = timezone.now()
            PasswordResetToken.objects.filter(keycloak_id=tok.keycloak_id, used_at__isnull=True).update(used_at=now)
        kc.clear_required_actions(tok.keycloak_id)
        kc.logout_sessions(tok.keycloak_id)
        return Response({"detail": "Your password has been changed. You can sign in now."})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        s = ChangePasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            kc.password_grant(request.user.email, s.validated_data["current_password"])
        except kc.KeycloakError as e:
            if e.status in (400, 401):
                return fail("Your current password is incorrect.", status.HTTP_400_BAD_REQUEST)
            return fail(UNAVAILABLE, status.HTTP_502_BAD_GATEWAY)
        try:
            kc.set_password(request.user.profile.keycloak_id, s.validated_data["new_password"], temporary=False)
        except kc.KeycloakError as e:
            if e.status == 400:
                return fail(e.description or "That password is not allowed.", status.HTTP_400_BAD_REQUEST)
            return fail(UNAVAILABLE, status.HTTP_502_BAD_GATEWAY)
        return Response({"detail": "Password changed."})
