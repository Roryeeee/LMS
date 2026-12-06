import pytest
from rest_framework.test import APIClient

from catalog.models import Author, Book
from tests.conftest import make_profile

pytestmark = pytest.mark.django_db


def as_user(profile, roles):
    c = APIClient()
    c.force_authenticate(user=profile.user, token={"realm_access": {"roles": roles}})
    return c


def test_librarian_creates_book_with_new_authors():
    c = as_user(make_profile("lib", "librarian"), ["librarian"])
    r = c.post("/api/staff/books/", {"title": "Emma", "isbn": "9", "authors": ["Jane Austen"],
                                     "genres": ["Classic"]}, format="json")
    assert r.status_code == 201 and r.data["authors"] == ["Jane Austen"]
    assert Author.objects.filter(name="Jane Austen").exists()


def test_member_cannot_create_book():
    c = as_user(make_profile("mem"), ["member"])
    r = c.post("/api/staff/books/", {"title": "X", "isbn": "1", "authors": ["A"]}, format="json")
    assert r.status_code == 403
    assert not Book.objects.exists()


def test_member_search_for_picker():
    lib = make_profile("lib", "librarian")
    make_profile("alice")
    make_profile("bob")
    r = as_user(lib, ["librarian"]).get("/api/staff/members/?q=ali")
    assert [m["email"] for m in r.data["results"]] == ["alice@x.com"]
