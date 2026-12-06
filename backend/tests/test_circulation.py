import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from freezegun import freeze_time

from catalog.models import BookCopy
from circulation import services
from circulation.models import BorrowRecord
from circulation.tasks import mark_overdue_and_assess_fines, send_due_reminders
from tests.conftest import make_profile

pytestmark = pytest.mark.django_db(transaction=True)


def test_checkout_and_return(staff, member, copy):
    loan = services.checkout("C1", member.pk, staff)
    copy.refresh_from_db()
    assert copy.status == BookCopy.Status.BORROWED and loan.issued_by == staff
    with pytest.raises(services.CopyUnavailable):
        services.checkout("C1", member.pk, staff)
    services.return_copy("C1", staff)
    copy.refresh_from_db()
    assert copy.status == BookCopy.Status.AVAILABLE


def test_loan_limit(staff, member, copy):
    member.max_active_loans = 0
    member.save()
    with pytest.raises(services.MemberNotEligible):
        services.checkout("C1", member.pk, staff)


def test_fines_blocks_checkout(staff, member, copy):
    member.outstanding_fines = Decimal("10.00")
    member.save()
    with pytest.raises(services.MemberNotEligible):
        services.checkout("C1", member.pk, staff)


def test_concurrent_checkout_only_one_wins(staff, member, copy):
    other = make_profile("other")
    results = []

    def go(m):
        try:
            services.checkout("C1", m.pk, staff)
            results.append("ok")
        except services.CopyUnavailable:
            results.append("unavailable")
        finally:
            connection.close()

    ts = [threading.Thread(target=go, args=(m,)) for m in (member, other)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(results) == ["ok", "unavailable"]
    assert BorrowRecord.objects.filter(copy=copy, returned_at__isnull=True).count() == 1


def test_overdue_fine_job_is_idempotent(staff, member, copy):
    loan = services.checkout("C1", member.pk, staff)
    with freeze_time(loan.due_date + timedelta(days=4, hours=1)):
        mark_overdue_and_assess_fines()
        mark_overdue_and_assess_fines()
    member.refresh_from_db()
    loan.refresh_from_db()
    assert loan.status == "overdue" and member.outstanding_fines == Decimal("2.00")


def test_due_reminder_sent_once(staff, member, copy, mailoutbox, settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    loan = services.checkout("C1", member.pk, staff)
    with freeze_time(loan.due_date - timedelta(hours=40)):
        assert send_due_reminders() == 1
        assert send_due_reminders() == 0
    assert len(mailoutbox) == 1


def test_overdue_email_sent_once(staff, member, copy, mailoutbox, settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    loan = services.checkout("C1", member.pk, staff)
    with freeze_time(loan.due_date + timedelta(days=2, hours=1)):
        mark_overdue_and_assess_fines()
    with freeze_time(loan.due_date + timedelta(days=3, hours=1)):
        mark_overdue_and_assess_fines()
    assert [m.subject for m in mailoutbox] == ["Your book is overdue"]


def test_return_promotes_oldest_waiting_request(staff, member, copy, mailoutbox, settings):
    from circulation import reservations as rsv
    settings.CELERY_TASK_ALWAYS_EAGER = True
    first, second = make_profile("first"), make_profile("second")
    services.checkout("C1", member.pk, staff)
    r1, r2 = rsv.request(first, copy.book_id), rsv.request(second, copy.book_id)
    services.return_copy("C1", staff)
    r1.refresh_from_db(); r2.refresh_from_db(); copy.refresh_from_db()
    assert r1.status == "approved" and r1.copy_id == copy.pk and r2.status == "pending"
    assert copy.status == "reserved"


def test_damaged_return_does_not_promote(staff, member, copy):
    from circulation import reservations as rsv
    other = make_profile("other")
    services.checkout("C1", member.pk, staff)
    r = rsv.request(other, copy.book_id)
    services.return_copy("C1", staff, damaged=True)
    r.refresh_from_db()
    assert r.status == "pending"
