"""Login, sign-up and password endpoints, backed by Django users and our own tokens."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from notifications.email import notify
from notifications.tasks import send_password_changed_email, send_password_reset_email, send_welcome_email
from . import tokens
from .models import PasswordResetToken, Profile
from .serializers import (ChangePasswordSerializer, FirstPasswordSerializer, ForgotSerializer, LoginSerializer,
                          ProfileSerializer, RegisterSerializer, ResetSerializer)

User = get_user_model()
GENERIC_LOGIN_ERROR = "Email or password is incorrect."


def user_payload(profile):
    return {**ProfileSerializer(profile).data, "roles": [profile.role]}


def session_response(user, code=status.HTTP_200_OK):
    """Our JSON + the httpOnly refresh cookie."""
    access, expires_in = tokens.issue_access(user)
    return _with_cookie(Response({"access_token": access, "expires_in": expires_in,
                                  "user": user_payload(user.profile)}, status=code), tokens.issue_refresh(user))


def _with_cookie(resp, refresh):
    resp.set_cookie(settings.REFRESH_COOKIE_NAME, refresh, max_age=settings.REFRESH_TOKEN_DAYS * 86400,
                    httponly=True, samesite="Strict", secure=not settings.DEBUG, path="/api/auth/")
    return resp


def clear_cookie(resp):
    resp.delete_cookie(settings.REFRESH_COOKIE_NAME, path="/api/auth/", samesite="Strict")
    return resp


def fail(detail, http_status, **extra):
    return Response({"detail": detail, **extra}, status=http_status)


def password_problem(password, user=None):
    """Django's password rules as one readable sentence, or None when the password is fine."""
    try:
        validate_password(password, user)
    except ValidationError as e:
        return " ".join(e.messages)
    return None


def find_user(email):
    return User.objects.select_related("profile").filter(username__iexact=email, is_active=True,
                                                         profile__isnull=False).first()


class AuthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class LoginView(AuthView):
    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = find_user(s.validated_data["email"])
        if not user or not user.check_password(s.validated_data["password"]):
            return fail(GENERIC_LOGIN_ERROR, status.HTTP_401_UNAUTHORIZED)
        if user.profile.must_change_password:  # only revealed after the password was right
            return fail("You need to choose a new password before signing in.", status.HTTP_409_CONFLICT,
                        code="password_change_required")
        return session_response(user)


class FirstPasswordView(AuthView):
    """Staff with an emailed temporary password choose their own on first sign-in."""

    def post(self, request):
        s = FirstPasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        user = find_user(d["email"])
        if not user or not user.check_password(d["temp_password"]):
            return fail("The temporary password is incorrect.", status.HTTP_401_UNAUTHORIZED)
        if not user.profile.must_change_password:
            return fail("This account does not need a new password.", status.HTTP_400_BAD_REQUEST)
        problem = password_problem(d["new_password"], user)
        if problem:
            return fail(problem, status.HTTP_400_BAD_REQUEST)
        _set_password(user, d["new_password"])
        return session_response(user)


def _set_password(user, new_password):
    """Set the password, end every other session, and tell the owner."""
    user.set_password(new_password)
    user.save(update_fields=["password"])
    Profile.objects.filter(user=user, must_change_password=True).update(must_change_password=False)
    tokens.revoke_all(user)
    notify(send_password_changed_email, user.pk)


class RefreshView(AuthView):
    def post(self, request):
        raw = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not raw:
            return fail("Not signed in.", status.HTTP_401_UNAUTHORIZED)
        result = tokens.rotate(raw)
        if not result:
            return clear_cookie(fail("Your session has ended.", status.HTTP_401_UNAUTHORIZED))
        user, new_raw = result
        access, expires_in = tokens.issue_access(user)
        return _with_cookie(Response({"access_token": access, "expires_in": expires_in,
                                      "user": user_payload(user.profile)}), new_raw)


class LogoutView(AuthView):
    def post(self, request):
        raw = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if raw:
            tokens.revoke(raw)
        return clear_cookie(Response(status=status.HTTP_204_NO_CONTENT))


class RegisterView(AuthView):
    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        email = d["email"].lower()
        if User.objects.filter(username__iexact=email).exists():
            return fail("An account with this email already exists.", status.HTTP_409_CONFLICT)
        problem = password_problem(d["password"], User(username=email, email=email, first_name=d["first_name"],
                                                       last_name=d["last_name"]))
        if problem:
            return fail(problem, status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                user = User.objects.create_user(username=email, email=email, password=d["password"],
                                                first_name=d["first_name"], last_name=d["last_name"])
                profile = Profile.objects.create(user=user, role=Profile.Role.MEMBER)
                notify(send_welcome_email, profile.pk)
        except IntegrityError:
            return fail("An account with this email already exists.", status.HTTP_409_CONFLICT)
        return session_response(user, status.HTTP_201_CREATED)


class ForgotView(AuthView):
    """Always answers 200 so it cannot be used to discover which emails have accounts."""

    def post(self, request):
        s = ForgotSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        email = s.validated_data["email"].lower()
        user = find_user(email)
        if user:
            token = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                user=user, email=email, token_hash=tokens.hash_token(token),
                expires_at=timezone.now() + timedelta(minutes=settings.PASSWORD_RESET_TTL_MINUTES))
            notify(send_password_reset_email, email, user.first_name, token)
        return Response({"detail": "If that email has an account, a reset link is on its way."})


class ResetView(AuthView):
    def post(self, request):
        s = ResetSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        invalid = fail("This link is invalid or has expired.", status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            tok = (PasswordResetToken.objects.select_for_update(of=("self",)).select_related("user")
                   .filter(token_hash=tokens.hash_token(s.validated_data["token"])).first())
            if not tok or tok.used_at or tok.expires_at < timezone.now():
                return invalid
            problem = password_problem(s.validated_data["new_password"], tok.user)
            if problem:
                return fail(problem, status.HTTP_400_BAD_REQUEST)
            _set_password(tok.user, s.validated_data["new_password"])
            PasswordResetToken.objects.filter(user=tok.user, used_at__isnull=True).update(used_at=timezone.now())
        return Response({"detail": "Your password has been changed. You can sign in now."})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        s = ChangePasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(s.validated_data["current_password"]):
            return fail("Your current password is incorrect.", status.HTTP_400_BAD_REQUEST)
        problem = password_problem(s.validated_data["new_password"], user)
        if problem:
            return fail(problem, status.HTTP_400_BAD_REQUEST)
        _set_password(user, s.validated_data["new_password"])
        return Response({"detail": "Password changed."})
