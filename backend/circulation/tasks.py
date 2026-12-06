from datetime import timedelta

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from accounts.models import Profile
from notifications.email import notify
from notifications.tasks import send_due_reminder_email, send_overdue_email
from .models import BorrowRecord, Reservation
from .services import calc_fine


def send_due_reminders():
    now = timezone.now()
    loans = BorrowRecord.objects.filter(
        returned_at__isnull=True, reminder_sent_at__isnull=True,
        due_date__gt=now, due_date__lte=now + timedelta(hours=48))
    count = 0
    for loan in loans:
        # Mark first, send after commit: a crash in between skips one reminder instead of sending two.
        with transaction.atomic():
            loan.reminder_sent_at = now
            loan.save(update_fields=["reminder_sent_at"])
            notify(send_due_reminder_email, loan.pk)
        count += 1
    return count


def mark_overdue_and_assess_fines():
    now = timezone.now()
    ids = list(BorrowRecord.objects.filter(returned_at__isnull=True, due_date__lt=now).values_list("pk", flat=True))
    for pk in ids:
        with transaction.atomic():
            loan = BorrowRecord.objects.select_for_update().get(pk=pk)
            if loan.returned_at:
                continue
            new_fine = calc_fine(loan.due_date, now)
            delta = new_fine - loan.fine_amount
            first_notice = loan.overdue_notified_at is None
            loan.status, loan.fine_amount = BorrowRecord.Status.OVERDUE, new_fine
            if first_notice:
                loan.overdue_notified_at = now
            loan.save(update_fields=["status", "fine_amount", "overdue_notified_at"])
            if first_notice:
                notify(send_overdue_email, pk)
            if delta:
                Profile.objects.filter(pk=loan.member_id).update(outstanding_fines=F("outstanding_fines") + delta)
    return len(ids)


def expire_reservations():
    """Release holds that were not collected in time, so the copy goes back on the shelf."""
    from .reservations import expire
    ids = list(Reservation.objects.filter(status=Reservation.Status.APPROVED, expires_at__lt=timezone.now())
               .values_list("pk", flat=True))
    return sum(1 for pk in ids if expire(pk))
