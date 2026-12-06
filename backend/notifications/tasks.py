"""One function per email. They are plain functions; call them through notifications.email.notify."""
from django.conf import settings
from django.utils import timezone

from .email import send_templated


def _first(user):
    return user.first_name or user.username


def send_welcome_email(profile_id):
    from accounts.models import Profile
    u = Profile.objects.select_related("user").get(pk=profile_id).user
    send_templated("welcome", u.email, {"first_name": _first(u), "login_url": f"{settings.FRONTEND_URL}/login"})


def send_staff_credentials_email(profile_id, temp_password):
    from accounts.models import Profile
    u = Profile.objects.select_related("user").get(pk=profile_id).user
    send_templated("staff_credentials", u.email, {"first_name": _first(u), "email": u.email,
                   "temp_password": temp_password, "login_url": f"{settings.FRONTEND_URL}/login"})


def send_password_reset_email(email, first_name, token):
    send_templated("password_reset", email, {
        "first_name": first_name or "there", "link": f"{settings.FRONTEND_URL}/reset?token={token}",
        "ttl_minutes": settings.PASSWORD_RESET_TTL_MINUTES})


def send_password_changed_email(user_id):
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.get(pk=user_id)
    send_templated("password_changed", u.email, {"first_name": _first(u), "when": timezone.now()})


def _loan(loan_id):
    from circulation.models import BorrowRecord
    return BorrowRecord.objects.select_related("member__user", "copy__book", "copy__branch").get(pk=loan_id)


def send_loan_receipt_email(loan_id):
    loan = _loan(loan_id)
    u = loan.member.user
    send_templated("loan_receipt", u.email, {
        "first_name": _first(u), "title": loan.copy.book.title, "barcode": loan.copy.barcode,
        "branch": loan.copy.branch.name, "borrowed_at": loan.borrowed_at, "due_date": loan.due_date})


def send_return_receipt_email(loan_id):
    loan = _loan(loan_id)
    u = loan.member.user
    send_templated("return_receipt", u.email, {
        "first_name": _first(u), "title": loan.copy.book.title, "returned_at": loan.returned_at,
        "fine": loan.fine_amount, "outstanding": loan.member.outstanding_fines})


def send_loan_renewed_email(loan_id):
    loan = _loan(loan_id)
    u = loan.member.user
    send_templated("loan_renewed", u.email, {
        "first_name": _first(u), "title": loan.copy.book.title, "due_date": loan.due_date,
        "renewals_left": max(settings.MAX_RENEWALS - loan.renewal_count, 0)})


def send_due_reminder_email(loan_id):
    loan = _loan(loan_id)
    u = loan.member.user
    send_templated("due_reminder", u.email, {"first_name": _first(u), "title": loan.copy.book.title,
                                              "due_date": loan.due_date})


def send_overdue_email(loan_id):
    loan = _loan(loan_id)
    if loan.returned_at:
        return
    u = loan.member.user
    send_templated("overdue", u.email, {"first_name": _first(u), "title": loan.copy.book.title,
                                         "due_date": loan.due_date, "fine": loan.fine_amount})


def _reservation(res_id):
    from circulation.models import Reservation
    return Reservation.objects.select_related("member__user", "book", "copy__branch").get(pk=res_id)


def send_reservation_ready_email(reservation_id):
    r = _reservation(reservation_id)
    if not r.copy:
        return
    u = r.member.user
    send_templated("reservation_ready", u.email, {
        "first_name": _first(u), "title": r.book.title, "branch": r.copy.branch.name,
        "barcode": r.copy.barcode, "expires": r.expires_at})


def send_reservation_rejected_email(reservation_id):
    r = _reservation(reservation_id)
    u = r.member.user
    send_templated("reservation_rejected", u.email, {"first_name": _first(u), "title": r.book.title, "note": r.note})


def send_reservation_expired_email(reservation_id):
    r = _reservation(reservation_id)
    u = r.member.user
    send_templated("reservation_expired", u.email, {"first_name": _first(u), "title": r.book.title})


def send_payment_receipt_email(payment_id):
    from accounts.models import Payment
    p = Payment.objects.select_related("member__user").get(pk=payment_id)
    u = p.member.user
    waiver = p.kind == Payment.Kind.WAIVER
    send_templated("payment_receipt", u.email, {
        "first_name": _first(u), "waiver": waiver, "kind_label": "waiver" if waiver else "payment",
        "amount": p.amount, "reason": p.reason, "balance": p.member.outstanding_fines, "when": p.created_at})


def send_account_status_email(profile_id):
    from accounts.models import Profile
    p = Profile.objects.select_related("user").get(pk=profile_id)
    u = p.user
    send_templated("account_status", u.email, {"first_name": _first(u), "suspended": p.is_suspended,
                   "status_word": "suspended" if p.is_suspended else "reinstated"})
