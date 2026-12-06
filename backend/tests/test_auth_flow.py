import re
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from accounts import tokens
from accounts.models import PasswordResetToken, Profile, RefreshToken
from tests.conftest import as_user

pytestmark = pytest.mark.django_db

PW = "correct-horse-9"


def mk(email="ann@x.com", password=PW, role="member", must_change=False):
    u = get_user_model().objects.create_user(username=email, email=email, password=password, first_name="Ann")
    return Profile.objects.create(user=u, role=role, must_change_password=must_change)


def post(path, data=None, client=None):
    return (client or APIClient()).post(f"/api/auth/{path}/", data or {}, format="json")


def test_login_sets_httponly_cookie(settings):
    mk()
    r = post("login", {"email": "Ann@x.com", "password": PW})
    assert r.status_code == 200 and r.data["access_token"] and r.data["user"]["roles"] == ["member"]
    cookie = r.cookies["lms_refresh"]
    assert cookie["httponly"] and cookie["samesite"] == "Strict" and cookie["path"] == "/api/auth/"
    assert "refresh_token" not in r.data
    assert APIClient().credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access_token']}") is None


def test_wrong_password_and_unknown_user_are_the_same_401():
    mk()
    a = post("login", {"email": "ann@x.com", "password": "nope"})
    b = post("login", {"email": "ghost@x.com", "password": "nope"})
    assert a.status_code == b.status_code == 401 and a.data == b.data and "lms_refresh" not in a.cookies


def test_temporary_password_requires_change():
    mk(must_change=True)
    r = post("login", {"email": "ann@x.com", "password": PW})
    assert r.status_code == 409 and r.data["code"] == "password_change_required"
    # a wrong password must NOT reveal that the account needs setup
    assert post("login", {"email": "ann@x.com", "password": "nope"}).status_code == 401


def test_first_password_flow_logs_in_and_clears_flag():
    p = mk(must_change=True)
    r = post("first-password", {"email": "ann@x.com", "temp_password": PW, "new_password": "brand-new-pass-1"})
    assert r.status_code == 200 and r.data["access_token"]
    p.refresh_from_db()
    assert not p.must_change_password and p.user.check_password("brand-new-pass-1")
    assert post("login", {"email": "ann@x.com", "password": "brand-new-pass-1"}).status_code == 200


def test_first_password_rejects_wrong_temp_password_and_normal_accounts():
    mk(must_change=True)
    r = post("first-password", {"email": "ann@x.com", "temp_password": "guess", "new_password": "brand-new-pass-1"})
    assert r.status_code == 401
    Profile.objects.update(must_change_password=False)
    r = post("first-password", {"email": "ann@x.com", "temp_password": PW, "new_password": "brand-new-pass-1"})
    assert r.status_code == 400


def test_refresh_needs_cookie_rotates_and_detects_reuse():
    mk()
    assert post("refresh").status_code == 401
    login = post("login", {"email": "ann@x.com", "password": PW})
    old = login.cookies["lms_refresh"].value
    c = APIClient()
    c.cookies["lms_refresh"] = old
    r = post("refresh", client=c)
    new = r.cookies["lms_refresh"].value
    assert r.status_code == 200 and new and new != old and r.data["access_token"]
    # replaying the old token is treated as theft: it fails and the whole session family is revoked
    c.cookies["lms_refresh"] = old
    r = post("refresh", client=c)
    assert r.status_code == 401 and r.cookies["lms_refresh"].value == ""
    c.cookies["lms_refresh"] = new
    assert post("refresh", client=c).status_code == 401


def test_refresh_token_expires():
    p = mk()
    raw = tokens.issue_refresh(p.user)
    RefreshToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    c = APIClient()
    c.cookies["lms_refresh"] = raw
    assert post("refresh", client=c).status_code == 401


def test_logout_revokes_and_clears_cookie():
    p = mk()
    raw = tokens.issue_refresh(p.user)
    c = APIClient()
    c.cookies["lms_refresh"] = raw
    r = post("logout", client=c)
    assert r.status_code == 204 and r.cookies["lms_refresh"].value == ""
    assert post("refresh", client=c).status_code == 401


def test_register_creates_member_and_logs_in():
    r = post("register", {"first_name": "Ann", "last_name": "Lee", "email": "Ann@x.com", "password": PW})
    assert r.status_code == 201 and "lms_refresh" in r.cookies and r.data["user"]["roles"] == ["member"]
    p = Profile.objects.get(user__username="ann@x.com")
    assert p.role == "member" and p.user.check_password(PW)


def test_register_duplicate_short_and_common_passwords():
    ok = {"first_name": "A", "last_name": "B", "email": "ann@x.com", "password": PW}
    assert post("register", ok).status_code == 201
    assert post("register", ok).status_code == 409
    assert post("register", {**ok, "email": "b@x.com", "password": "short"}).status_code == 400
    assert post("register", {**ok, "email": "b@x.com", "password": "password123"}).status_code == 400


def _reset_token(mailoutbox):
    return re.search(r"token=([\w-]+)", mailoutbox[-1].body).group(1)


def test_forgot_always_200_and_only_mails_real_accounts(mailoutbox, django_capture_on_commit_callbacks):
    mk()
    with django_capture_on_commit_callbacks(execute=True):
        assert post("forgot", {"email": "ghost@x.com"}).status_code == 200
    assert PasswordResetToken.objects.count() == 0 and mailoutbox == []
    with django_capture_on_commit_callbacks(execute=True):
        assert post("forgot", {"email": "ann@x.com"}).status_code == 200
    assert PasswordResetToken.objects.count() == 1 and len(mailoutbox) == 1
    token = _reset_token(mailoutbox)
    assert token not in PasswordResetToken.objects.get().token_hash  # only a hash is stored


def test_reset_token_works_once_and_ends_sessions(mailoutbox, django_capture_on_commit_callbacks):
    p = mk(must_change=True)
    session = tokens.issue_refresh(p.user)
    with django_capture_on_commit_callbacks(execute=True):
        post("forgot", {"email": "ann@x.com"})
    token = _reset_token(mailoutbox)
    with django_capture_on_commit_callbacks(execute=True):
        assert post("reset", {"token": token, "new_password": "new-secret-pass-1"}).status_code == 200
    p.refresh_from_db()
    assert p.user.check_password("new-secret-pass-1") and not p.must_change_password
    assert tokens.rotate(session) is None  # old sessions are gone
    assert mailoutbox[-1].subject.endswith("password was changed")
    assert post("reset", {"token": token, "new_password": "another-one-pass-1"}).status_code == 400


def test_reset_token_expires_and_garbage_fails(mailoutbox, django_capture_on_commit_callbacks):
    mk()
    with django_capture_on_commit_callbacks(execute=True):
        post("forgot", {"email": "ann@x.com"})
    token = _reset_token(mailoutbox)
    PasswordResetToken.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    assert post("reset", {"token": token, "new_password": "new-secret-pass-1"}).status_code == 400
    assert post("reset", {"token": "garbage", "new_password": "new-secret-pass-1"}).status_code == 400


def test_change_password_requires_current():
    p = mk()
    c = as_user(p, ["member"])
    assert post("change-password", {"current_password": "wrong", "new_password": "new-secret-pass-1"}, c).status_code == 400
    assert post("change-password", {"current_password": PW, "new_password": "new-secret-pass-1"}, c).status_code == 200
    p.refresh_from_db()
    assert p.user.check_password("new-secret-pass-1")
    assert APIClient().post("/api/auth/change-password/", {}, format="json").status_code in (401, 403)
