import hashlib
import json

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.core.cache import cache
from django.db.models import Count, Q
from django_redis import get_redis_connection

from .models import Book

VERSION_KEY = "catalog:version"
POPULAR_KEY = "catalog:popular"
MAX_QUERY_LEN = 100
POPULAR_MAX_ENTRIES = 500


def _version():
    return cache.get(VERSION_KEY, 1)


def bump_catalog_version():
    try:
        cache.incr(VERSION_KEY)
    except ValueError:
        cache.set(VERSION_KEY, 2, None)


def cache_key(params):
    norm = json.dumps(sorted((k, str(v).strip().lower()) for k, v in params.items() if v), separators=(",", ":"))
    return f"catalog:v{_version()}:{hashlib.sha1(norm.encode()).hexdigest()}"


def record_search(q):
    q = (q or "").strip().lower()
    if q:
        conn = get_redis_connection("default")
        conn.zincrby(POPULAR_KEY, 1, q[:MAX_QUERY_LEN])
        # Keep only the top entries so anonymous traffic cannot grow the set without bound.
        conn.zremrangebyrank(POPULAR_KEY, 0, -(POPULAR_MAX_ENTRIES + 1))


def popular_searches(n=10):
    raw = get_redis_connection("default").zrevrange(POPULAR_KEY, 0, n - 1, withscores=True)
    return [{"query": k.decode(), "count": int(s)} for k, s in raw]


def search_books(q=None, genre=None, author=None, branch=None):
    qs = Book.objects.prefetch_related("authors", "genres").annotate(
        available_copies=Count("copies", filter=Q(copies__status="available"), distinct=True),
        total_copies=Count("copies", distinct=True))
    if q:
        query = SearchQuery(q, config="english")
        qs = qs.filter(search_vector=query).annotate(rank=SearchRank("search_vector", query)).order_by("-rank", "title")
    else:
        qs = qs.order_by("title")
    if genre:
        qs = qs.filter(genres__name__iexact=genre)
    if author:
        qs = qs.filter(authors__name__icontains=author)
    if branch:
        qs = qs.filter(copies__branch_id=branch)
    return qs.distinct()
