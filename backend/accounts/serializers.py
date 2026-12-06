from rest_framework import serializers
from .models import Payment, Profile


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    name = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = ["id", "email", "first_name", "last_name", "name", "role", "phone",
                  "outstanding_fines", "max_active_loans", "is_suspended"]

    def get_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


class StaffCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()


class MemberSerializer(ProfileSerializer):
    """Member row/detail for staff. Only is_suspended, max_active_loans and phone can be changed."""
    active_loans = serializers.IntegerField(read_only=True)

    class Meta(ProfileSerializer.Meta):
        fields = ProfileSerializer.Meta.fields + ["active_loans", "created_at"]
        read_only_fields = ["id", "email", "name", "role", "outstanding_fines", "created_at"]


class PaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=0.01)


class WaiverSerializer(PaymentSerializer):
    reason = serializers.CharField(max_length=200)


class PaymentRecordSerializer(serializers.ModelSerializer):
    received_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = ["id", "kind", "amount", "reason", "created_at", "received_by_name"]

    def get_received_by_name(self, obj):
        u = obj.received_by.user
        return u.get_full_name() or u.email


# --- auth ---------------------------------------------------------------------------
class PasswordField(serializers.CharField):
    def __init__(self, **kw):
        super().__init__(min_length=8, max_length=128, trim_whitespace=False, write_only=True, **kw)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class RegisterSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=60)
    last_name = serializers.CharField(max_length=60)
    email = serializers.EmailField()
    password = PasswordField()


class FirstPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()
    temp_password = serializers.CharField(trim_whitespace=False, write_only=True)
    new_password = PasswordField()


class ForgotSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = PasswordField()


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False, write_only=True)
    new_password = PasswordField()
