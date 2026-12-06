from django.core.cache import cache
from django.db.models import Count, ProtectedError, Q
from django.conf import settings
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework.response import Response

from accounts.permissions import IsLibrarian
from .models import Book, BookCopy, Branch, Genre
from .search import MAX_QUERY_LEN, _version, cache_key, popular_searches, record_search, search_books
from .serializers import BookSerializer, BranchSerializer, CopySerializer, GenreSerializer, StaffBookSerializer


class SearchThrottle(AnonRateThrottle):
    scope = "search"


PAGE_SIZE = 20


@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([SearchThrottle])
def book_search(request):
    params = {k: request.query_params.get(k) for k in ("q", "genre", "author", "branch", "page")}
    if params["q"]:
        params["q"] = params["q"].strip()[:MAX_QUERY_LEN]
    try:
        page = max(int(params["page"] or 1), 1)
    except ValueError:
        page = 1
    params["page"] = str(page)
    key = cache_key(params)
    data = cache.get(key)
    if data is None:
        try:
            qs = search_books(**{k: v for k, v in params.items() if k != "page"})
            count = qs.count()
        except (ValueError, TypeError):  # e.g. a non-numeric branch id
            return Response({"detail": "Invalid filter."}, status=status.HTTP_400_BAD_REQUEST)
        books = list(qs[(page - 1) * PAGE_SIZE: page * PAGE_SIZE])
        data = {"count": count, "page": page, "results": BookSerializer(books, many=True).data}
        cache.set(key, data, settings.SEARCH_CACHE_TTL)
    if data["count"]:
        record_search(params["q"])
    return Response(data)


@api_view(["GET"])
@permission_classes([AllowAny])
def stats(request):
    """Headline numbers and lending rules for the public pages."""
    def build():
        return {
            "titles": Book.objects.count(),
            "copies": BookCopy.objects.count(),
            "available": BookCopy.objects.filter(status=BookCopy.Status.AVAILABLE).count(),
            "branches": Branch.objects.count(),
            "genres": Genre.objects.count(),
            "loan_period_days": settings.LOAN_PERIOD_DAYS,
            "fine_per_day": str(settings.FINE_PER_DAY),
            "max_fine_per_loan": str(settings.MAX_FINE_PER_LOAN),
            "max_fine_before_block": str(settings.MAX_FINE_BEFORE_BLOCK),
        }
    return Response(cache.get_or_set(f"catalog:v{_version()}:stats", build, settings.SEARCH_CACHE_TTL))


@api_view(["GET"])
@permission_classes([AllowAny])
def popular(request):
    return Response(popular_searches())


class BookDetail(RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = BookSerializer
    queryset = Book.objects.all()

    def get_object(self):
        return search_books().get(pk=self.kwargs["pk"])


class BookCopies(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CopySerializer
    pagination_class = None

    def get_queryset(self):
        return BookCopy.objects.filter(book_id=self.kwargs["pk"]).select_related("branch")


class BranchList(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = BranchSerializer
    queryset = Branch.objects.all()
    pagination_class = None


class GenreList(ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = GenreSerializer
    queryset = Genre.objects.all()
    pagination_class = None


class StaffCopyViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarian]
    serializer_class = CopySerializer
    queryset = BookCopy.objects.select_related("branch", "book")
    filterset_fields = ["status", "branch", "book", "barcode"]

    def get_queryset(self):
        qs = super().get_queryset().order_by("book__title", "barcode")
        q = self.request.query_params.get("q", "").strip()
        return qs.filter(Q(barcode__icontains=q) | Q(book__title__icontains=q)) if q else qs


class StaffBookViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarian]
    serializer_class = StaffBookSerializer
    queryset = Book.objects.prefetch_related("authors", "genres").order_by("title")


class StaffBranchViewSet(viewsets.ModelViewSet):
    permission_classes = [IsLibrarian]
    serializer_class = BranchSerializer
    queryset = Branch.objects.annotate(copy_count=Count("copies")).order_by("name")
    pagination_class = None

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"detail": "This branch still holds copies. Move or remove them first."},
                            status=status.HTTP_409_CONFLICT)
