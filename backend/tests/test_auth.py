import pytest
from rest_framework.test import APIClient
from accounts.authentication import KeycloakJWTAuthentication

pytestmark = pytest.mark.django_db


def test_librarian_claims_set_role(settings):
    p = KeycloakJWTAuthentication.get_or_create_profile(
        {"sub": "abc", "preferred_username": "bob", "realm_access": {"roles": ["librarian"]}})
    assert p.role == "librarian"


def test_staff_endpoints_reject_anonymous():
    assert APIClient().get("/api/staff/overdue/").status_code in (401, 403)


def test_public_catalog_open(copy):
    r = APIClient().get("/api/catalog/books/?q=dune")
    assert r.status_code == 200


def test_public_stats(copy):
    r = APIClient().get("/api/catalog/stats/")
    assert r.status_code == 200
    assert r.data["titles"] == 1 and r.data["available"] == 1 and r.data["loan_period_days"] == 14


def test_profile_relinks_when_keycloak_id_changes():
    """Keycloak rebuilt: same person, new `sub`. Keep their profile and loans instead of crashing."""
    from django.contrib.auth import get_user_model
    from accounts.models import Profile
    user = get_user_model().objects.create(username="ann@x.com", email="ann@x.com")
    old = Profile.objects.create(user=user, keycloak_id="old-id", role="member", max_active_loans=9)
    claims = {"sub": "new-id", "preferred_username": "ann@x.com", "email": "ann@x.com",
              "realm_access": {"roles": ["librarian"]}}
    p = KeycloakJWTAuthentication.get_or_create_profile(claims)
    assert p.pk == old.pk and Profile.objects.count() == 1
    p.refresh_from_db()
    assert p.keycloak_id == "new-id" and p.role == "librarian" and p.max_active_loans == 9
