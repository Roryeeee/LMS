import pytest
from django.contrib.auth import get_user_model

from accounts.models import Profile
from catalog.models import Author, Book, BookCopy, Branch


def make_profile(name, role="member", **kw):
    u = get_user_model().objects.create(username=name, email=f"{name}@x.com")
    return Profile.objects.create(user=u, role=role, **kw)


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


def as_user(profile, roles=None):
    """Authenticate as this profile. `roles` is accepted for old call sites; the role comes from the profile."""
    from rest_framework.test import APIClient
    c = APIClient()
    c.force_authenticate(user=profile.user)
    return c


@pytest.fixture(autouse=True)
def no_throttle(monkeypatch):
    monkeypatch.setattr("rest_framework.throttling.ScopedRateThrottle.allow_request", lambda self, r, v: True)
    monkeypatch.setattr("rest_framework.throttling.AnonRateThrottle.allow_request", lambda self, r, v: True)


@pytest.fixture(autouse=True)
def _local_cache(settings):
    """Tests do not need the shared database cache (or Redis)."""
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
