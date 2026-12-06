from rest_framework import serializers
from .models import BorrowRecord, Reservation


class LoanSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source="copy.book.title", read_only=True)
    barcode = serializers.CharField(source="copy.barcode", read_only=True)
    member_email = serializers.CharField(source="member.user.email", read_only=True)
    from_reservation = serializers.BooleanField(read_only=True, default=False)
    renewals_left = serializers.SerializerMethodField()

    class Meta:
        model = BorrowRecord
        fields = ["id", "title", "barcode", "member", "member_email", "borrowed_at", "due_date",
                  "returned_at", "fine_amount", "status", "from_reservation", "renewal_count", "renewals_left"]

    def get_renewals_left(self, obj):
        from django.conf import settings
        return 0 if obj.returned_at else max(settings.MAX_RENEWALS - obj.renewal_count, 0)


class CheckoutSerializer(serializers.Serializer):
    barcode = serializers.CharField()
    member_id = serializers.IntegerField()


class ReturnSerializer(serializers.Serializer):
    barcode = serializers.CharField()
    damaged = serializers.BooleanField(default=False)


class ReservationSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source="book.title", read_only=True)
    authors = serializers.SerializerMethodField()
    member_name = serializers.SerializerMethodField()
    member_email = serializers.CharField(source="member.user.email", read_only=True)
    copy_barcode = serializers.CharField(source="copy.barcode", read_only=True, default=None)
    branch_name = serializers.CharField(source="copy.branch.name", read_only=True, default=None)
    available_copies = serializers.IntegerField(read_only=True)

    class Meta:
        model = Reservation
        fields = ["id", "book", "book_title", "authors", "member", "member_name", "member_email", "status", "copy",
                  "copy_barcode", "branch_name", "requested_at", "decided_at", "expires_at", "note", "available_copies"]

    def get_authors(self, obj):
        return [a.name for a in obj.book.authors.all()]

    def get_member_name(self, obj):
        return obj.member.user.get_full_name() or obj.member.user.email


class ReservationRequestSerializer(serializers.Serializer):
    book = serializers.IntegerField()


class ApproveSerializer(serializers.Serializer):
    copy = serializers.IntegerField(required=False)


class RejectSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, max_length=300)
