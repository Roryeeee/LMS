from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from accounts.models import Payment
from circulation import reservations as rsv, services
from notifications import tasks
from tests.conftest import as_user, make_profile

pytestmark = pytest.mark.django_db(transaction=True)


def subjects(box):
    return [m.subject for m in box]


def test_every_email_has_html_and_text_parts_and_a_subject(staff, member, copy, mailoutbox):
    loan = services.checkout("C1", member.pk, staff)
    res_member = make_profile("res")
    r = rsv.request(res_member, copy.book_id)
    rsv.reject(r.pk, staff, note="Out of stock <b>sorry</b> & more")
    pay = Payment.objects.create(member=member, amount=Decimal("2.00"), received_by=staff, kind="waiver", reason="Goodwill")
    mailoutbox.clear()
    for fn, args in [
        (tasks.send_welcome_email, (member.pk,)),
        (tasks.send_staff_credentials_email, (staff.pk, "Tmp-Pass-1")),
        (tasks.send_password_reset_email, ("a@x.com", "Ann", "tok123")),
        (tasks.send_password_changed_email, (member.user.pk,)),
        (tasks.send_loan_receipt_email, (loan.pk,)),
        (tasks.send_return_receipt_email, (loan.pk,)),
        (tasks.send_loan_renewed_email, (loan.pk,)),
        (tasks.send_due_reminder_email, (loan.pk,)),
        (tasks.send_overdue_email, (loan.pk,)),
        (tasks.send_reservation_rejected_email, (r.pk,)),
        (tasks.send_reservation_expired_email, (r.pk,)),
        (tasks.send_payment_receipt_email, (pay.pk,)),
        (tasks.send_account_status_email, (member.pk,)),
    ]:
        fn(*args)
    # overdue is skipped for a loan that is not returned? it is open, so all 13 send
    assert len(mailoutbox) == 13
    for m in mailoutbox:
        assert m.subject and "{" not in m.subject and m.body.strip()
        html, mime = m.alternatives[0]
        assert mime == "text/html" and "<html" in html and "{{" not in html and "{%" not in m.body
        assert "&amp;amp;" not in html and "&amp;" not in m.body  # text part is not HTML-escaped
    note = [m for m in mailoutbox if m.subject == "About your reservation request"][0]
    assert "<b>sorry</b> & more" in note.body                      # plain text is verbatim
    assert "&lt;b&gt;sorry&lt;/b&gt; &amp; more" in note.alternatives[0][0]  # HTML is escaped


def test_password_reset_email_contains_the_link(settings, mailoutbox):
    settings.FRONTEND_URL = "https://lib.example.org"
    tasks.send_password_reset_email("a@x.com", "", "tok123")
    m = mailoutbox[0]
    assert "https://lib.example.org/reset?token=tok123" in m.body and "Hello there" in m.body
    assert "https://lib.example.org/reset?token=tok123" in m.alternatives[0][0]


def test_checkout_return_and_renew_send_receipts(staff, member, copy, mailoutbox):
    loan = services.checkout("C1", member.pk, staff)
    assert subjects(mailoutbox) == ["You borrowed “Dune”"]
    assert "Copy: C1" in mailoutbox[0].body
    services.renew(loan.pk)
    assert mailoutbox[-1].subject == "“Dune” has been renewed" and "1 more time" in mailoutbox[-1].body
    services.return_copy("C1", staff)
    assert mailoutbox[-1].subject == "Thanks for returning “Dune”" and "no fine" in mailoutbox[-1].body


def test_late_return_mentions_the_fine(staff, member, copy, mailoutbox):
    from freezegun import freeze_time
    loan = services.checkout("C1", member.pk, staff)
    with freeze_time(loan.due_date + timedelta(days=3, hours=1)):
        services.return_copy("C1", staff)
    assert "fine of 1.50" in mailoutbox[-1].body


def test_reservation_expiry_emails_the_member(staff, member, copy, mailoutbox):
    r = rsv.request(member, copy.book_id)
    rsv.approve(r.pk, staff)
    mailoutbox.clear()
    from circulation.reservations import Reservation
    Reservation.objects.filter(pk=r.pk).update(expires_at=timezone.now() - timedelta(hours=1))
    from circulation.tasks import expire_reservations
    assert expire_reservations() == 1
    assert subjects(mailoutbox) == ["Your reservation has expired"]


def test_payments_and_waivers_send_receipts(staff, member, mailoutbox):
    member.outstanding_fines = Decimal("5.00")
    member.save()
    c = as_user(staff, ["librarian"])
    assert c.post(f"/api/staff/members/{member.pk}/payments/", {"amount": "2.00"}, format="json").status_code == 200
    assert mailoutbox[-1].subject == "Receipt: payment of 2.00" and "Balance now: 3.00" in mailoutbox[-1].body
    assert c.post(f"/api/staff/members/{member.pk}/waivers/", {"amount": "1.00", "reason": "Goodwill"}, format="json").status_code == 200
    assert mailoutbox[-1].subject == "Receipt: waiver of 1.00" and "Reason: Goodwill" in mailoutbox[-1].body


def test_suspending_and_reinstating_emails_only_on_change(staff, member, mailoutbox):
    c = as_user(staff, ["librarian"])
    url = f"/api/staff/members/{member.pk}/"
    c.patch(url, {"is_suspended": True}, format="json")
    c.patch(url, {"is_suspended": True}, format="json")  # no change, no email
    c.patch(url, {"is_suspended": False}, format="json")
    assert [s.rsplit(" ", 1)[-1] for s in subjects(mailoutbox)] == ["suspended", "reinstated"]


def test_staff_creation_emails_temporary_password(staff, mailoutbox):
    c = as_user(staff, ["librarian"])
    r = c.post("/api/staff/accounts/", {"email": "New@x.com", "first_name": "N", "last_name": "L"}, format="json")
    assert r.status_code == 201
    m = mailoutbox[-1]
    assert m.to == ["new@x.com"] and "Temporary password:" in m.body
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.get(username="new@x.com")
    temp = m.body.split("Temporary password: ")[1].split()[0]
    assert u.check_password(temp) and u.profile.must_change_password and u.profile.role == "librarian"
    assert c.post("/api/staff/accounts/", {"email": "new@x.com", "first_name": "N", "last_name": "L"}, format="json").status_code == 409


def test_an_smtp_failure_never_breaks_the_action(staff, member, copy, settings, caplog):
    settings.EMAIL_BACKEND = "tests.test_emails.BrokenBackend"
    loan = services.checkout("C1", member.pk, staff)
    assert loan.pk and "Could not send" in caplog.text


from django.core.mail.backends.base import BaseEmailBackend  # noqa: E402


class BrokenBackend(BaseEmailBackend):
    def send_messages(self, messages):
        raise ConnectionError("smtp down")
