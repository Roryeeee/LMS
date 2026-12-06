import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from catalog.models import Book


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()


def test_bad_page_value_does_not_500(copy):
    r = APIClient().get("/api/catalog/books/", {"page": "abc"})
    assert r.status_code == 200 and r.data["page"] == 1


def test_search_paginates_in_the_database(db):
    for i in range(25):
        Book.objects.create(title=f"Book {i:02d}", isbn=f"i{i}")
    c = APIClient()
    p1, p2 = c.get("/api/catalog/books/").data, c.get("/api/catalog/books/", {"page": 2}).data
    assert p1["count"] == p2["count"] == 25
    assert len(p1["results"]) == 20 and len(p2["results"]) == 5


def test_bad_branch_filter_is_a_400(copy):
    assert APIClient().get("/api/catalog/books/", {"branch": "x"}).status_code == 400


def test_empty_results_are_not_recorded_as_popular(copy):
    c = APIClient()
    c.get("/api/catalog/books/", {"q": "zzzznothing"})
    c.get("/api/catalog/books/", {"q": "dune"})
    queries = [p["query"] for p in c.get("/api/catalog/popular-searches/").data]
    assert "dune" in queries and "zzzznothing" not in queries


def test_health_endpoints(db):
    c = APIClient()
    assert c.get("/api/healthz").status_code == 200
    assert c.get("/api/readyz").status_code == 200
