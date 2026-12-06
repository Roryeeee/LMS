from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Profile
from accounts.permissions import IsLibrarian
from catalog.models import BookCopy
from . import reservations as rsv, services
from .models import BorrowRecord, Reservation
from .serializers import (ApproveSerializer, CheckoutSerializer, LoanSerializer, RejectSerializer,
                          ReservationRequestSerializer, ReservationSerializer, ReturnSerializer)

QS = BorrowRecord.objects.select_related("copy__book", "member__user")


def _run(fn, *args, **kw):
    try:
        return Response(LoanSerializer(fn(*args, **kw)).data, status=status.HTTP_200_OK)
    except (services.CopyUnavailable, services.RenewalRefused) as e:
        return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
    except services.MemberNotEligible as e:
        return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)
    except services.CirculationError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CheckoutView(APIView):
    permission_classes = [IsLibrarian]

    def post(self, request):
        s = CheckoutSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return _run(services.checkout, s.validated_data["barcode"], s.validated_data["member_id"], request.user.profile)


class ReturnView(APIView):
    permission_classes = [IsLibrarian]

    def post(self, request):
        s = ReturnSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return _run(services.return_copy, s.validated_data["barcode"], request.user.profile, s.validated_data["damaged"])


class MyLoans(ListAPIView):
    serializer_class = LoanSerializer

    def get_queryset(self):
        return QS.filter(member=self.request.user.profile).order_by("-borrowed_at")


class MyLoanRenew(APIView):
    def post(self, request, pk):
        return _run(services.renew, pk, member=request.user.profile)


class StaffLoanRenew(APIView):
    permission_classes = [IsLibrarian]

    def post(self, request, pk):
        return _run(services.renew, pk)


class OverdueLoans(ListAPIView):
    permission_classes = [IsLibrarian]
    serializer_class = LoanSerializer

    def get_queryset(self):
        return QS.filter(status=BorrowRecord.Status.OVERDUE, returned_at__isnull=True).order_by("due_date")


class MemberLoans(ListAPIView):
    permission_classes = [IsLibrarian]
    serializer_class = LoanSerializer

    def get_queryset(self):
        return QS.filter(member_id=self.kwargs["pk"]).order_by("-borrowed_at")


def _name(p):
    return p.user.get_full_name() or p.user.email or p.user.username


class DashboardView(APIView):
    """Headline numbers and the latest desk activity for the librarian dashboard."""
    permission_classes = [IsLibrarian]

    def get(self, request):
        now = timezone.now()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        open_loans = BorrowRecord.objects.filter(returned_at__isnull=True)
        base = BorrowRecord.objects.select_related("copy__book", "member__user", "issued_by__user")
        events = [{"kind": "issued", "at": l.borrowed_at, "title": l.copy.book.title, "barcode": l.copy.barcode,
                   "member": _name(l.member), "staff": _name(l.issued_by)}
                  for l in base.order_by("-borrowed_at")[:12]]
        events += [{"kind": "returned", "at": l.returned_at, "title": l.copy.book.title, "barcode": l.copy.barcode,
                    "member": _name(l.member), "staff": _name(l.issued_by)}
                   for l in base.filter(returned_at__isnull=False).order_by("-returned_at")[:12]]
        events.sort(key=lambda e: e["at"], reverse=True)
        return Response({
            "loans_today": BorrowRecord.objects.filter(borrowed_at__gte=start).count(),
            "returns_today": BorrowRecord.objects.filter(returned_at__gte=start).count(),
            "active_loans": open_loans.count(),
            "overdue": open_loans.filter(status=BorrowRecord.Status.OVERDUE).count(),
            "copies_total": BookCopy.objects.count(),
            "copies_available": BookCopy.objects.filter(status=BookCopy.Status.AVAILABLE).count(),
            "members": Profile.objects.filter(role=Profile.Role.MEMBER).count(),
            "fines_outstanding": str(Profile.objects.aggregate(t=Sum("outstanding_fines"))["t"] or 0),
            "reservations_pending": Reservation.objects.filter(status=Reservation.Status.PENDING).count(),
            "reservations_approvable": (Reservation.objects.filter(status=Reservation.Status.PENDING)
                                        .annotate(free=Count("book__copies", filter=Q(book__copies__status="available")))
                                        .filter(free__gt=0).count()),
            "reservations_ready": Reservation.objects.filter(status=Reservation.Status.APPROVED).count(),
            "recent": events[:12],
        })


# --- Reservations -----------------------------------------------------------------------

def reservations_qs():
    return (Reservation.objects.select_related("book", "member__user", "copy__branch")
            .prefetch_related("book__authors")
            .annotate(available_copies=Count("book__copies", filter=Q(book__copies__status="available"), distinct=True)))


def _reservation_response(fn, *args, ok=status.HTTP_200_OK, **kw):
    try:
        res = fn(*args, **kw)
    except rsv.ReservationConflict as e:
        return Response({"detail": str(e)}, status=status.HTTP_409_CONFLICT)
    except services.MemberNotEligible as e:
        return Response({"detail": str(e)}, status=status.HTTP_403_FORBIDDEN)
    except services.CirculationError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(ReservationSerializer(reservations_qs().get(pk=res.pk)).data, status=ok)


class MyReservations(ListAPIView):
    """Members list their own reservations (GET) or ask for a book (POST {book})."""
    serializer_class = ReservationSerializer

    def get_queryset(self):
        """`?status=active` (pending + on hold), `history` (everything closed), or all (default)."""
        qs = reservations_qs().filter(member=self.request.user.profile)
        st = self.request.query_params.get("status")
        if st == "active":
            qs = qs.filter(status__in=Reservation.ACTIVE)
        elif st == "history":
            qs = qs.exclude(status__in=Reservation.ACTIVE)
        return qs.order_by("-requested_at")

    def post(self, request):
        s = ReservationRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return _reservation_response(rsv.request, request.user.profile, s.validated_data["book"], ok=status.HTTP_201_CREATED)


class MyReservationCancel(APIView):
    def post(self, request, pk):
        return _reservation_response(rsv.cancel, pk, request.user.profile)


class StaffReservations(ListAPIView):
    """`?status=pending|approved|history|all` (default pending), `?q=` member or title. The queue is oldest first."""
    permission_classes = [IsLibrarian]
    serializer_class = ReservationSerializer

    def get_queryset(self):
        qs = reservations_qs()
        st = self.request.query_params.get("status", "pending")
        if st == "history":
            qs = qs.exclude(status__in=Reservation.ACTIVE)
        elif st != "all":
            qs = qs.filter(status=st)
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(book__title__icontains=q) | Q(member__user__email__icontains=q)
                           | Q(member__user__first_name__icontains=q) | Q(member__user__last_name__icontains=q))
        return qs.order_by("requested_at" if st == "pending" else "-requested_at")


class StaffReservationApprove(APIView):
    permission_classes = [IsLibrarian]

    def post(self, request, pk):
        s = ApproveSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return _reservation_response(rsv.approve, pk, request.user.profile, s.validated_data.get("copy"))


class StaffReservationReject(APIView):
    permission_classes = [IsLibrarian]

    def post(self, request, pk):
        s = RejectSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return _reservation_response(rsv.reject, pk, request.user.profile, s.validated_data.get("note", ""))


class StaffReservationCancel(APIView):
    permission_classes = [IsLibrarian]

    def post(self, request, pk):
        return _reservation_response(rsv.cancel, pk, request.user.profile, is_staff=True)
