import hashlib
import json

from django.contrib.postgres.search import SearchQuery, SearchRank
from django.core.cache import cache
from django.db.models import Count, F, Q

from .models import Book, SearchTerm

VERSION_KEY = "catalog:version"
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
    q = (q or "").strip().lower()[:MAX_QUERY_LEN]
    if not q:
        return
    term, created = SearchTerm.objects.get_or_create(query=q)
    if not created:
        SearchTerm.objects.filter(pk=term.pk).update(count=F("count") + 1)
        return
    # Keep only the top entries so anonymous traffic cannot grow the table without bound.
    if SearchTerm.objects.count() > POPULAR_MAX_ENTRIES:
        keep = SearchTerm.objects.order_by("-count", "-pk").values_list("pk", flat=True)[:POPULAR_MAX_ENTRIES]
        SearchTerm.objects.exclude(pk__in=list(keep)).delete()


def popular_searches(n=10):
    return [{"query": t.query, "count": t.count} for t in SearchTerm.objects.order_by("-count", "query")[:n]]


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
