import secrets
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from notifications.tasks import send_staff_credentials_email
from . import keycloak_admin
from .models import Payment, Profile
from .permissions import IsLibrarian, _roles
from .serializers import (MemberSerializer, PaymentRecordSerializer, PaymentSerializer, ProfileSerializer,
                          StaffCreateSerializer, WaiverSerializer)


class MeView(APIView):
    def get(self, request):
        roles = [r for r in _roles(request) if r in ("librarian", "member")]
        return Response({**ProfileSerializer(request.user.profile).data, "roles": roles})


class StaffAccountsView(APIView):
    permission_classes = [IsLibrarian]

    def get(self, request):
        qs = Profile.objects.filter(role=Profile.Role.LIBRARIAN).select_related("user")
        return Response(ProfileSerializer(qs, many=True).data)

    def post(self, request):
        s = StaffCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        temp_password = secrets.token_urlsafe(10)
        try:
            kc_id = keycloak_admin.create_user(d["email"], d["first_name"], d["last_name"], temp_password)
        except keycloak_admin.KeycloakError as e:
            if e.status == 409:
                return Response({"email": ["An account with this email already exists."]}, status=status.HTTP_409_CONFLICT)
            raise
        with transaction.atomic():
            user = get_user_model().objects.create(
                username=d["email"], email=d["email"], first_name=d["first_name"], last_name=d["last_name"])
            profile = Profile.objects.create(user=user, keycloak_id=kc_id, role=Profile.Role.LIBRARIAN)
        send_staff_credentials_email.delay(profile.id, temp_password)
        return Response(ProfileSerializer(profile).data, status=status.HTTP_201_CREATED)


def members_qs():
    return (Profile.objects.filter(role=Profile.Role.MEMBER).select_related("user")
            .annotate(active_loans=Count("loans", filter=Q(loans__returned_at__isnull=True)))
            .order_by("user__first_name", "user__email"))


class MemberListView(ListAPIView):
    """Staff member table. `?q=` searches name/email, `?suspended=true|false` filters."""
    permission_classes = [IsLibrarian]
    serializer_class = MemberSerializer

    def get_queryset(self):
        qs = members_qs()
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(user__email__icontains=q) | Q(user__first_name__icontains=q)
                           | Q(user__last_name__icontains=q) | Q(user__username__icontains=q))
        susp = self.request.query_params.get("suspended")
        if susp in ("true", "false"):
            qs = qs.filter(is_suspended=(susp == "true"))
        return qs


class MemberDetailView(RetrieveUpdateAPIView):
    permission_classes = [IsLibrarian]
    serializer_class = MemberSerializer
    queryset = members_qs()
    http_method_names = ["get", "patch", "head", "options"]


def _settle(request, pk, serializer_class, kind):
    """Take a payment or waive a fine. Either way the balance never goes below zero."""
    s = serializer_class(data=request.data)
    s.is_valid(raise_exception=True)
    with transaction.atomic():
        member = get_object_or_404(Profile.objects.select_for_update(), pk=pk, role=Profile.Role.MEMBER)
        applied = min(s.validated_data["amount"], member.outstanding_fines)
        if applied <= Decimal("0"):
            return Response({"detail": "This member owes nothing."}, status=status.HTTP_400_BAD_REQUEST)
        member.outstanding_fines -= applied
        member.save(update_fields=["outstanding_fines"])
        Payment.objects.create(member=member, amount=applied, received_by=request.user.profile, kind=kind,
                               reason=s.validated_data.get("reason", ""))
    return Response(MemberSerializer(members_qs().get(pk=pk)).data)


class MemberPaymentView(APIView):
    """Record a fine payment taken at the desk."""
    permission_classes = [IsLibrarian]

    def post(self, request, pk):
        return _settle(request, pk, PaymentSerializer, Payment.Kind.PAYMENT)


class MemberWaiverView(APIView):
    """Waive part or all of a member's fines. A reason is required and kept on the record."""
    permission_classes = [IsLibrarian]

    def post(self, request, pk):
        return _settle(request, pk, WaiverSerializer, Payment.Kind.WAIVER)


class MemberPaymentList(ListAPIView):
    """A member's payment and waiver history, as seen by staff."""
    permission_classes = [IsLibrarian]
    serializer_class = PaymentRecordSerializer

    def get_queryset(self):
        return Payment.objects.filter(member_id=self.kwargs["pk"]).select_related("received_by__user").order_by("-created_at")


class MyPayments(ListAPIView):
    serializer_class = PaymentRecordSerializer

    def get_queryset(self):
        return Payment.objects.filter(member=self.request.user.profile).select_related("received_by__user").order_by("-created_at")
