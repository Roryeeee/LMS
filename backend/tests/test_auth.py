import pytest
from rest_framework.test import APIClient

from accounts import tokens

pytestmark = pytest.mark.django_db


def test_staff_endpoints_reject_anonymous():
    assert APIClient().get("/api/staff/overdue/").status_code in (401, 403)


def test_public_catalog_open(copy):
    r = APIClient().get("/api/catalog/books/?q=dune")
    assert r.status_code == 200


def test_public_stats(copy):
    r = APIClient().get("/api/catalog/stats/")
    assert r.status_code == 200
    assert r.data["titles"] == 1 and r.data["available"] == 1 and r.data["loan_period_days"] == 14


def _bearer(token):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


def test_access_token_authenticates_and_role_comes_from_database(staff):
    token, _ = tokens.issue_access(staff.user)
    r = _bearer(token).get("/api/me/")
    assert r.status_code == 200 and r.data["roles"] == ["librarian"]
    staff.role = "member"
    staff.save()  # demoted: the same token stops working for staff endpoints at once
    assert _bearer(token).get("/api/me/").data["roles"] == ["member"]
    assert _bearer(token).get("/api/staff/members/").status_code == 403


def test_bad_expired_and_foreign_tokens_are_rejected(member, settings):
    import jwt
    assert _bearer("garbage").get("/api/me/").status_code == 401
    settings.ACCESS_TOKEN_MINUTES = -1
    expired, _ = tokens.issue_access(member.user)
    assert _bearer(expired).get("/api/me/").status_code == 401
    forged = jwt.encode({"sub": str(member.user.pk), "type": "access", "exp": 9999999999}, "other-key", algorithm="HS256")
    assert _bearer(forged).get("/api/me/").status_code == 401
    refresh_like = jwt.encode({"sub": str(member.user.pk), "type": "refresh", "exp": 9999999999},
                              settings.JWT_SIGNING_KEY, algorithm="HS256")
    assert _bearer(refresh_like).get("/api/me/").status_code == 401


def test_inactive_user_is_rejected(member):
    token, _ = tokens.issue_access(member.user)
    member.user.is_active = False
    member.user.save()
    assert _bearer(token).get("/api/me/").status_code == 401
