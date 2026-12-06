from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from accounts.models import Profile
from catalog.models import BookCopy
from catalog.search import bump_catalog_version
from .models import BorrowRecord, Reservation


class CirculationError(Exception):
    pass


class CopyUnavailable(CirculationError):
    pass


class MemberNotEligible(CirculationError):
    pass


def _mail(task_name, *args):
    from notifications import tasks
    from notifications.email import notify
    notify(getattr(tasks, task_name), *args)


def calc_fine(due_date, until):
    days = max((until - due_date).days, 0)
    return min(Decimal(days) * settings.FINE_PER_DAY, settings.MAX_FINE_PER_LOAN)


def checkout(barcode, member_id, staff):
    try:
        with transaction.atomic():
            try:
                copy = BookCopy.objects.select_for_update().get(barcode=barcode)
            except BookCopy.DoesNotExist:
                raise CirculationError("Unknown barcode")
            try:
                member = Profile.objects.select_for_update().get(pk=member_id)
            except Profile.DoesNotExist:
                raise CirculationError("Unknown member")
            held = None
            if copy.status == BookCopy.Status.RESERVED:
                # A held copy can only go to the member it is held for. Reserved copies with no hold
                # attached (the old hand-set status) stay unavailable.
                held = (Reservation.objects.select_for_update()
                        .filter(copy=copy, status=Reservation.Status.APPROVED).select_related("member__user").first())
                if not held:
                    raise CopyUnavailable("Copy is Reserved")
                if held.member_id != member.pk:
                    who = held.member.user.get_full_name() or held.member.user.email
                    raise CopyUnavailable(f"Held for {who} until {held.expires_at:%d.%m.%Y}")
            elif copy.status != BookCopy.Status.AVAILABLE:
                raise CopyUnavailable(f"Copy is {copy.get_status_display()}")
            if member.is_suspended:
                raise MemberNotEligible("Member is suspended")
            if member.outstanding_fines >= settings.MAX_FINE_BEFORE_BLOCK:
                raise MemberNotEligible("Outstanding fines too high")
            open_loans = BorrowRecord.objects.filter(member=member, returned_at__isnull=True)
            if open_loans.count() >= member.max_active_loans:
                raise MemberNotEligible("Loan limit reached")
            if open_loans.filter(status=BorrowRecord.Status.OVERDUE).exists():
                raise MemberNotEligible("Member has overdue loans")
            now = timezone.now()
            loan = BorrowRecord.objects.create(
                copy=copy, member=member, issued_by=staff, borrowed_at=now,
                due_date=now + timedelta(days=settings.LOAN_PERIOD_DAYS))
            copy.status = BookCopy.Status.BORROWED
            copy.save(update_fields=["status"])
            if held:
                held.status, held.loan = Reservation.Status.COLLECTED, loan
                held.save(update_fields=["status", "loan"])
            loan.from_reservation = held is not None
    except IntegrityError:
        raise CopyUnavailable("Copy was just checked out by someone else")
    bump_catalog_version()
    _mail("send_loan_receipt_email", loan.pk)
    return loan


def return_copy(barcode, staff, damaged=False):
    with transaction.atomic():
        try:
            copy = BookCopy.objects.select_for_update().get(barcode=barcode)
        except BookCopy.DoesNotExist:
            raise CirculationError("Unknown barcode")
        try:
            loan = BorrowRecord.objects.select_for_update().get(copy=copy, returned_at__isnull=True)
        except BorrowRecord.DoesNotExist:
            raise CirculationError("Copy is not on loan")
        now = timezone.now()
        new_fine = calc_fine(loan.due_date, now)
        delta = new_fine - loan.fine_amount
        loan.returned_at, loan.fine_amount, loan.status = now, new_fine, BorrowRecord.Status.RETURNED
        loan.save()
        if delta:
            Profile.objects.filter(pk=loan.member_id).update(outstanding_fines=F("outstanding_fines") + delta)
        copy.status = BookCopy.Status.IN_MAINTENANCE if damaged else BookCopy.Status.AVAILABLE
        copy.save(update_fields=["status"])
    bump_catalog_version()
    _mail("send_return_receipt_email", loan.pk)
    if not damaged:
        _promote_waitlist(copy.book_id, staff)
    return loan


def _promote_waitlist(book_id, staff):
    """A copy just came back: hold it for the member who has waited longest. Never fails the return."""
    from . import reservations
    first = (Reservation.objects.filter(book_id=book_id, status=Reservation.Status.PENDING)
             .order_by("requested_at", "pk").values_list("pk", flat=True).first())
    if first is None:
        return
    try:
        reservations.approve(first, staff)
    except CirculationError:
        pass  # e.g. another librarian approved it, or the copy was taken meanwhile
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception("Waitlist promotion failed for book %s", book_id)


class RenewalRefused(CirculationError):
    """The loan cannot be renewed right now (409)."""


def renew(loan_id, member=None):
    """Extend an open loan by RENEWAL_DAYS from its current due date.

    `member` limits the lookup to that member's own loans (the member endpoint). Lock order is the
    copy first, then the loan, the same as return_copy, so a renewal never deadlocks against a return.
    """
    copy_id = BorrowRecord.objects.values_list("copy_id", flat=True).filter(pk=loan_id).first()
    if copy_id is None:
        raise CirculationError("Unknown loan")
    with transaction.atomic():
        copy = BookCopy.objects.select_for_update().get(pk=copy_id)
        loan = BorrowRecord.objects.select_for_update().get(pk=loan_id)
        if member is not None and loan.member_id != member.pk:
            raise CirculationError("Unknown loan")  # do not reveal other members' loans
        if loan.returned_at:
            raise RenewalRefused("This loan has already been returned.")
        owner = Profile.objects.get(pk=loan.member_id)
        if owner.is_suspended:
            raise MemberNotEligible("Member is suspended")
        if loan.status == BorrowRecord.Status.OVERDUE or loan.due_date < timezone.now():
            raise RenewalRefused("Overdue loans cannot be renewed. Return the book first.")
        if loan.renewal_count >= settings.MAX_RENEWALS:
            raise RenewalRefused(f"This loan has already been renewed {settings.MAX_RENEWALS} times.")
        waiting = Reservation.objects.filter(
            book_id=copy.book_id, status=Reservation.Status.PENDING).exclude(member_id=loan.member_id)
        if waiting.exists():
            raise RenewalRefused("Another member is waiting for this book.")
        loan.due_date = loan.due_date + timedelta(days=settings.RENEWAL_DAYS)
        loan.renewal_count += 1
        loan.reminder_sent_at = None  # allow a fresh due-soon reminder for the new date
        loan.save(update_fields=["due_date", "renewal_count", "reminder_sent_at"])
    _mail("send_loan_renewed_email", loan.pk)
    return loan
