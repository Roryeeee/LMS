from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts import auth_views, keycloak_admin as kc
from accounts.models import PasswordResetToken, Profile
from tests.conftest import as_user, make_profile

pytestmark = pytest.mark.django_db

CLAIMS = {"sub": "kc-1", "preferred_username": "ann@x.com", "email": "ann@x.com", "given_name": "Ann",
          "family_name": "Lee", "realm_access": {"roles": ["member"]}}
TOKENS = {"access_token": "AT", "expires_in": 300, "refresh_token": "RT", "refresh_expires_in": 1800}
BAD = kc.KeycloakError(401, "invalid_grant", "Invalid user credentials")
UNSET = kc.KeycloakError(400, "invalid_grant", "Account is not fully set up")


@pytest.fixture
def keycloak(monkeypatch):
    """A tiny in-memory Keycloak. `state` can be tweaked per test."""
    state = {"password": "secret123", "needs_setup": False, "exists": False, "calls": [], "sent": []}

    def grant(username, password):
        if password != state["password"]:
            raise BAD
        if state["needs_setup"]:
            raise UNSET
        return TOKENS

    def create_user(email, first, last, password, role="librarian", temporary=True):
        if state["exists"]:
            raise kc.KeycloakError(409, "exists", "exists")
        state.update(password=password, created=(email, role, temporary))
        return "kc-1"

    def set_password(uid, pw, temporary=False):
        state["password"] = pw
        state["calls"].append(("set_password", uid))

    monkeypatch.setattr(auth_views, "decode_token", lambda t: CLAIMS)
    monkeypatch.setattr(kc, "password_grant", grant)
    def refresh(rt):
        if rt != "RT":
            raise BAD
        return TOKENS

    monkeypatch.setattr(kc, "refresh_grant", refresh)
    monkeypatch.setattr(kc, "revoke", lambda rt: state["calls"].append(("revoke", rt)))
    monkeypatch.setattr(kc, "create_user", create_user)
    monkeypatch.setattr(kc, "find_user", lambda e: {"id": "kc-1", "firstName": "Ann"} if e == "ann@x.com" else None)
    monkeypatch.setattr(kc, "set_password", set_password)
    def clear(uid):
        state["needs_setup"] = False
        state["calls"].append(("clear", uid))

    monkeypatch.setattr(kc, "clear_required_actions", clear)
    monkeypatch.setattr(kc, "logout_sessions", lambda uid: state["calls"].append(("logout", uid)))
    monkeypatch.setattr(auth_views.send_password_reset_email, "delay", lambda *a: state["sent"].append(a))
    monkeypatch.setattr("notifications.tasks.send_welcome_email.delay", lambda *a: None)
    return state


def post(path, data=None, client=None):
    return (client or APIClient()).post(f"/api/auth/{path}/", data or {}, format="json")


def test_login_sets_httponly_cookie_and_creates_profile(keycloak):
    r = post("login", {"email": "Ann@x.com", "password": "secret123"})
    assert r.status_code == 200 and r.data["access_token"] == "AT" and r.data["user"]["roles"] == ["member"]
    cookie = r.cookies["lms_refresh"]
    assert cookie.value == "RT" and cookie["httponly"] and cookie["samesite"] == "Strict" and cookie["path"] == "/api/auth/"
    assert "refresh_token" not in r.data
    assert Profile.objects.filter(keycloak_id="kc-1").exists()


def test_wrong_password_is_generic_401(keycloak):
    r = post("login", {"email": "ann@x.com", "password": "nope"})
    assert r.status_code == 401 and "incorrect" in r.data["detail"] and "lms_refresh" not in r.cookies


def test_temporary_password_requires_change(keycloak):
    keycloak["needs_setup"] = True
    r = post("login", {"email": "ann@x.com", "password": "secret123"})
    assert r.status_code == 409 and r.data["code"] == "password_change_required"
    # a wrong password must NOT reveal that the account needs setup
    assert post("login", {"email": "ann@x.com", "password": "nope"}).status_code == 401


def test_first_password_flow_logs_in(keycloak):
    keycloak.update(needs_setup=True, password="temp-pass")
    r = post("first-password", {"email": "ann@x.com", "temp_password": "temp-pass", "new_password": "brand-new-1"})
    assert r.status_code == 200 and r.data["access_token"] == "AT"
    assert ("set_password", "kc-1") in keycloak["calls"] and ("clear", "kc-1") in keycloak["calls"]
    assert keycloak["password"] == "brand-new-1"


def test_first_password_rejects_wrong_temp_password(keycloak):
    keycloak["needs_setup"] = True
    r = post("first-password", {"email": "ann@x.com", "temp_password": "guess", "new_password": "brand-new-1"})
    assert r.status_code == 401 and not keycloak["calls"]


def test_refresh_needs_cookie_and_rotates(keycloak):
    assert post("refresh").status_code == 401
    c = APIClient()
    c.cookies["lms_refresh"] = "RT"
    r = post("refresh", client=c)
    assert r.status_code == 200 and r.cookies["lms_refresh"].value == "RT"
    c.cookies["lms_refresh"] = "stale"
    r = post("refresh", client=c)
    assert r.status_code == 401 and r.cookies["lms_refresh"].value == ""


def test_logout_revokes_and_clears_cookie(keycloak):
    c = APIClient()
    c.cookies["lms_refresh"] = "RT"
    r = post("logout", client=c)
    assert r.status_code == 204 and ("revoke", "RT") in keycloak["calls"] and r.cookies["lms_refresh"].value == ""


def test_register_creates_member_and_logs_in(keycloak):
    r = post("register", {"first_name": "Ann", "last_name": "Lee", "email": "ann@x.com", "password": "secret-pass"})
    assert r.status_code == 201 and keycloak["created"] == ("ann@x.com", "member", False)
    assert "lms_refresh" in r.cookies


def test_register_duplicate_email_and_short_password(keycloak):
    keycloak["exists"] = True
    ok = {"first_name": "A", "last_name": "B", "email": "ann@x.com", "password": "secret-pass"}
    assert post("register", ok).status_code == 409
    assert post("register", {**ok, "password": "short"}).status_code == 400


def test_forgot_always_200_and_only_mails_real_accounts(keycloak):
    assert post("forgot", {"email": "ghost@x.com"}).status_code == 200
    assert PasswordResetToken.objects.count() == 0 and keycloak["sent"] == []
    assert post("forgot", {"email": "ann@x.com"}).status_code == 200
    assert PasswordResetToken.objects.count() == 1 and len(keycloak["sent"]) == 1
    assert "secret" not in PasswordResetToken.objects.get().token_hash  # only a hash is stored


def test_reset_token_works_once(keycloak):
    post("forgot", {"email": "ann@x.com"})
    token = keycloak["sent"][0][2]
    assert post("reset", {"token": token, "new_password": "new-secret-1"}).status_code == 200
    assert keycloak["password"] == "new-secret-1" and ("logout", "kc-1") in keycloak["calls"]
    assert post("reset", {"token": token, "new_password": "another-one-1"}).status_code == 400


def test_reset_token_expires(keycloak):
    post("forgot", {"email": "ann@x.com"})
    token = keycloak["sent"][0][2]
    PasswordResetToken.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    assert post("reset", {"token": token, "new_password": "new-secret-1"}).status_code == 400
    assert post("reset", {"token": "garbage", "new_password": "new-secret-1"}).status_code == 400


def test_change_password_requires_current(keycloak):
    p = make_profile("ann")
    p.keycloak_id = "kc-1"; p.user.email = "ann@x.com"; p.save(); p.user.save()
    c = as_user(p, ["member"])
    assert post("change-password", {"current_password": "wrong", "new_password": "new-secret-1"}, c).status_code == 400
    assert post("change-password", {"current_password": "secret123", "new_password": "new-secret-1"}, c).status_code == 200
    assert keycloak["password"] == "new-secret-1"
    assert APIClient().post("/api/auth/change-password/", {}, format="json").status_code in (401, 403)


def test_keycloak_down_gives_502(keycloak, monkeypatch):
    def boom(u, p): raise kc.KeycloakError(500, "server_error", "")
    monkeypatch.setattr(kc, "password_grant", boom)
    assert post("login", {"email": "ann@x.com", "password": "x"}).status_code == 502
