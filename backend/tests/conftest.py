import pytest
from django.contrib.auth import get_user_model

from accounts.models import Profile
from catalog.models import Author, Book, BookCopy, Branch


def make_profile(name, role="member", **kw):
    u = get_user_model().objects.create(username=name, email=f"{name}@x.com")
    return Profile.objects.create(user=u, keycloak_id=name, role=role, **kw)


@pytest.fixture
def staff(db):
    return make_profile("staff", "librarian")


@pytest.fixture
def member(db):
    return make_profile("member")


@pytest.fixture
def copy(db):
    b = Book.objects.create(title="Dune", isbn="1", description="sand")
    b.authors.add(Author.objects.create(name="Frank Herbert"))
    return BookCopy.objects.create(book=b, barcode="C1", branch=Branch.objects.create(name="Main"))


def as_user(profile, roles):
    from rest_framework.test import APIClient
    c = APIClient()
    c.force_authenticate(user=profile.user, token={"realm_access": {"roles": roles}})
    return c


@pytest.fixture(autouse=True)
def no_throttle(monkeypatch):
    monkeypatch.setattr("rest_framework.throttling.ScopedRateThrottle.allow_request", lambda self, r, v: True)
    monkeypatch.setattr("rest_framework.throttling.AnonRateThrottle.allow_request", lambda self, r, v: True)
