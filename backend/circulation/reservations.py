"""Reservation requests: a member asks, a librarian approves, one copy is held until collected or expired.

Lock order is always copy -> reservation (the same order checkout uses: copy, member, reservation),
so approve/cancel/expire can never deadlock against a checkout of the held copy.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.models import Profile
from catalog.models import Book, BookCopy
from catalog.search import bump_catalog_version
from .models import BorrowRecord, Reservation
from .services import CirculationError, MemberNotEligible

log = logging.getLogger(__name__)
ACTIVE = Reservation.ACTIVE


class ReservationError(CirculationError):
    """Bad request (400)."""


class ReservationConflict(CirculationError):
    """The request clashes with current state (409)."""


class NoCopyAvailable(ReservationConflict):
    pass


def _notify(task_name, *args):
    """Queue an email after the transaction commits. A broker outage must never undo a decision."""
    def send():
        try:
            from notifications import tasks
            getattr(tasks, task_name).delay(*args)
        except Exception:  # noqa: BLE001
            log.exception("Could not queue %s", task_name)
    transaction.on_commit(send)


def request(member, book_id):
    try:
        book = Book.objects.get(pk=book_id)
    except Book.DoesNotExist:
        raise ReservationError("Unknown book.")
    with transaction.atomic():
        member = Profile.objects.select_for_update().get(pk=member.pk)  # serialises one member's requests
        if member.is_suspended:
            raise MemberNotEligible("Your account is suspended, so you cannot reserve books.")
        active = Reservation.objects.filter(member=member, status__in=ACTIVE)
        if active.count() >= settings.MAX_ACTIVE_RESERVATIONS:
            raise ReservationConflict(f"You can have up to {settings.MAX_ACTIVE_RESERVATIONS} active reservations at a time.")
        if active.filter(book=book).exists():
            raise ReservationConflict("You already have a request for this book.")
        if BorrowRecord.objects.filter(member=member, copy__book=book, returned_at__isnull=True).exists():
            raise ReservationConflict("You already have this book on loan.")
        try:
            return Reservation.objects.create(book=book, member=member)
        except IntegrityError:
            raise ReservationConflict("You already have a request for this book.")


def approve(res_id, staff, copy_id=None):
    try:
        book_id, current = Reservation.objects.values_list("book_id", "status").get(pk=res_id)
    except Reservation.DoesNotExist:
        raise ReservationError("Unknown reservation.")
    if current != Reservation.Status.PENDING:  # cheap early answer; re-checked under the lock below
        raise ReservationError("Only pending requests can be approved.")
    with transaction.atomic():
        free = BookCopy.objects.select_for_update(skip_locked=True).filter(book_id=book_id, status=BookCopy.Status.AVAILABLE)
        if copy_id:
            free = free.filter(pk=copy_id)
        copy = free.order_by("pk").first()
        if not copy:
            raise NoCopyAvailable("That copy is no longer available." if copy_id else "No copy of this book is on the shelf right now.")
        res = Reservation.objects.select_for_update().get(pk=res_id)
        if res.status != Reservation.Status.PENDING:
            raise ReservationError("Only pending requests can be approved.")
        now = timezone.now()
        copy.status = BookCopy.Status.RESERVED
        copy.save(update_fields=["status"])
        res.status, res.copy, res.decided_at, res.decided_by = Reservation.Status.APPROVED, copy, now, staff
        res.expires_at = now + timedelta(days=settings.RESERVATION_HOLD_DAYS)
        res.save()
        _notify("send_reservation_ready_email", res.pk)
    bump_catalog_version()
    return res


def _close(res_id, new_status, *, actor=None, member_only=None, note="", allowed=ACTIVE):
    """End an active reservation, releasing its copy if one is held."""
    copy_id = Reservation.objects.values_list("copy_id", flat=True).filter(pk=res_id).first()
    with transaction.atomic():
        copy = BookCopy.objects.select_for_update().filter(pk=copy_id).first() if copy_id else None
        try:
            res = Reservation.objects.select_for_update().get(pk=res_id)
        except Reservation.DoesNotExist:
            raise ReservationError("Unknown reservation.")
        if member_only is not None and res.member_id != member_only.pk:
            raise ReservationError("Unknown reservation.")  # do not reveal other members' requests
        if res.status not in allowed:
            raise ReservationError("This reservation is already closed.")
        released = res.status == Reservation.Status.APPROVED
        if released and copy and copy.status == BookCopy.Status.RESERVED:
            copy.status = BookCopy.Status.AVAILABLE
            copy.save(update_fields=["status"])
        res.status = new_status
        if actor:
            res.decided_by, res.decided_at = actor, timezone.now()
        if note:
            res.note = note[:300]
        res.save()
    if released:
        bump_catalog_version()
    return res


def reject(res_id, staff, note=""):
    res = _close(res_id, Reservation.Status.REJECTED, actor=staff, note=note, allowed=(Reservation.Status.PENDING,))
    transaction.on_commit(lambda: _safe("send_reservation_rejected_email", res.pk))
    return res


def cancel(res_id, actor, *, is_staff=False):
    return _close(res_id, Reservation.Status.CANCELLED, actor=actor if is_staff else None, member_only=None if is_staff else actor)


def expire(res_id):
    """Used by the nightly job. Returns True if a hold was released."""
    try:
        _close(res_id, Reservation.Status.EXPIRED, allowed=(Reservation.Status.APPROVED,))
        return True
    except ReservationError:
        return False


def _safe(task_name, *args):
    try:
        from notifications import tasks
        getattr(tasks, task_name).delay(*args)
    except Exception:  # noqa: BLE001
        log.exception("Could not queue %s", task_name)
