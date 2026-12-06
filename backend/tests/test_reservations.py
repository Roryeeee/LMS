from datetime import timedelta

import pytest
from django.utils import timezone
from freezegun import freeze_time

from catalog.models import Book, BookCopy
from circulation import reservations as rsv, services
from circulation.tasks import expire_reservations
from notifications import tasks as mail
from tests.conftest import as_user, make_profile

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mail.send_reservation_ready_email, "delay", lambda *a: sent.append(("ready", *a)))
    monkeypatch.setattr(mail.send_reservation_rejected_email, "delay", lambda *a: sent.append(("rejected", *a)))
    return sent


@pytest.fixture
def lib(db):
    return make_profile("lib", "librarian")


def more_copy(copy, barcode="C2"):
    return BookCopy.objects.create(book=copy.book, barcode=barcode, branch=copy.branch)


def other_book(copy, n=1):
    return Book.objects.create(title=f"Other {n}", isbn=f"x{n}")


# --- requesting -----------------------------------------------------------------------

def test_member_can_request_even_with_no_copy_free(member, copy):
    copy.status = "borrowed"; copy.save()
    r = rsv.request(member, copy.book_id)
    assert r.status == "pending" and r.copy is None


def test_request_rules(member, copy):
    rsv.request(member, copy.book_id)
    with pytest.raises(rsv.ReservationConflict):           # duplicate
        rsv.request(member, copy.book_id)
    rsv.request(member, other_book(copy, 1).pk)
    rsv.request(member, other_book(copy, 2).pk)
    with pytest.raises(rsv.ReservationConflict):           # fourth active request
        rsv.request(member, other_book(copy, 3).pk)


def test_suspended_member_and_book_on_loan_cannot_request(lib, member, copy):
    services.checkout("C1", member.pk, lib)
    with pytest.raises(rsv.ReservationConflict):           # already has this book
        rsv.request(member, copy.book_id)
    member.is_suspended = True; member.save()
    with pytest.raises(services.MemberNotEligible):
        rsv.request(member, other_book(copy).pk)


def test_unknown_book(member):
    with pytest.raises(rsv.ReservationError):
        rsv.request(member, 9999)


# --- approving ------------------------------------------------------------------------

def test_approve_reserves_a_copy_and_emails(lib, member, copy, outbox):
    r = rsv.request(member, copy.book_id)
    res = rsv.approve(r.pk, lib)
    copy.refresh_from_db()
    assert copy.status == "reserved" and res.status == "approved" and res.copy_id == copy.pk and res.decided_by == lib
    assert abs((res.expires_at - timezone.now()) - timedelta(days=3)) < timedelta(minutes=1)
    assert outbox == [("ready", r.pk)]


def test_approve_with_no_copy_free_is_409_and_changes_nothing(lib, member, copy):
    copy.status = "borrowed"; copy.save()
    r = rsv.request(member, copy.book_id)
    with pytest.raises(rsv.NoCopyAvailable):
        rsv.approve(r.pk, lib)
    r.refresh_from_db()
    assert r.status == "pending"


def test_approve_can_choose_a_copy_and_only_once(lib, member, copy):
    second = more_copy(copy)
    r = rsv.request(member, copy.book_id)
    rsv.approve(r.pk, lib, copy_id=second.pk)
    second.refresh_from_db(); copy.refresh_from_db()
    assert second.status == "reserved" and copy.status == "available"
    with pytest.raises(rsv.ReservationError):
        rsv.approve(r.pk, lib)


def test_reject_with_note(lib, member, copy, outbox):
    r = rsv.request(member, copy.book_id)
    res = rsv.reject(r.pk, lib, "Reference copy only")
    assert res.status == "rejected" and res.note == "Reference copy only" and ("rejected", r.pk) in outbox
    with pytest.raises(rsv.ReservationError):
        rsv.reject(r.pk, lib)


# --- the hold -------------------------------------------------------------------------

def test_held_copy_only_goes_to_its_member_and_marks_collected(lib, member, copy):
    other = make_profile("other")
    res = rsv.approve(rsv.request(member, copy.book_id).pk, lib)
    with pytest.raises(services.CopyUnavailable) as e:
        services.checkout("C1", other.pk, lib)
    assert "Held for" in str(e.value)
    loan = services.checkout("C1", member.pk, lib)
    res.refresh_from_db(); copy.refresh_from_db()
    assert res.status == "collected" and res.loan_id == loan.pk and loan.from_reservation is True
    assert copy.status == "borrowed"


def test_reserved_copy_without_a_hold_stays_unavailable(lib, member, copy):
    copy.status = "reserved"; copy.save()
    with pytest.raises(services.CopyUnavailable):
        services.checkout("C1", member.pk, lib)


def test_cancelling_an_approved_hold_releases_the_copy(lib, member, copy):
    res = rsv.approve(rsv.request(member, copy.book_id).pk, lib)
    rsv.cancel(res.pk, member)
    copy.refresh_from_db(); res.refresh_from_db()
    assert copy.status == "available" and res.status == "cancelled"
    with pytest.raises(rsv.ReservationError):
        rsv.cancel(res.pk, member)


def test_member_cannot_cancel_someone_elses_request(member, copy):
    other = make_profile("other")
    r = rsv.request(member, copy.book_id)
    with pytest.raises(rsv.ReservationError):
        rsv.cancel(r.pk, other)


def test_expiry_job_releases_uncollected_holds(lib, member, copy):
    res = rsv.approve(rsv.request(member, copy.book_id).pk, lib)
    with freeze_time(timezone.now() + timedelta(days=2)):
        assert expire_reservations() == 0
    with freeze_time(timezone.now() + timedelta(days=4)):
        assert expire_reservations() == 1
        assert expire_reservations() == 0                  # safe to run twice
    copy.refresh_from_db(); res.refresh_from_db()
    assert copy.status == "available" and res.status == "expired"


# --- API ------------------------------------------------------------------------------

def test_member_api_request_list_and_cancel(member, copy):
    c = as_user(member, ["member"])
    r = c.post("/api/me/reservations/", {"book": copy.book_id}, format="json")
    assert r.status_code == 201 and r.data["status"] == "pending" and r.data["book_title"] == "Dune"
    assert c.post("/api/me/reservations/", {"book": copy.book_id}, format="json").status_code == 409
    assert c.get("/api/me/reservations/").data["count"] == 1
    assert c.get("/api/me/reservations/?status=active").data["count"] == 1
    assert c.get("/api/me/reservations/?status=history").data["count"] == 0
    assert c.post(f"/api/me/reservations/{r.data['id']}/cancel/").status_code == 200
    assert c.get("/api/me/reservations/?status=history").data["count"] == 1
    assert c.post(f"/api/me/reservations/{r.data['id']}/cancel/").status_code == 400


def test_staff_api_flow(lib, member, copy):
    mc, sc = as_user(member, ["member"]), as_user(lib, ["librarian"])
    rid = mc.post("/api/me/reservations/", {"book": copy.book_id}, format="json").data["id"]
    queue = sc.get("/api/staff/reservations/").data["results"]
    assert [q["id"] for q in queue] == [rid] and queue[0]["available_copies"] == 1
    r = sc.post(f"/api/staff/reservations/{rid}/approve/", {}, format="json")
    assert r.status_code == 200 and r.data["status"] == "approved" and r.data["copy_barcode"] == "C1"
    assert sc.get("/api/staff/reservations/?status=approved").data["count"] == 1
    assert sc.post(f"/api/staff/reservations/{rid}/approve/", {}, format="json").status_code == 400
    assert sc.post(f"/api/staff/reservations/{rid}/cancel/").data["status"] == "cancelled"
    assert sc.get("/api/staff/reservations/?status=history").data["count"] == 1


def test_staff_approve_without_free_copy_is_409(lib, member, copy):
    copy.status = "borrowed"; copy.save()
    rid = as_user(member, ["member"]).post("/api/me/reservations/", {"book": copy.book_id}, format="json").data["id"]
    assert as_user(lib, ["librarian"]).post(f"/api/staff/reservations/{rid}/approve/", {}, format="json").status_code == 409


def test_members_cannot_use_staff_endpoints(member, copy):
    c = as_user(member, ["member"])
    assert c.get("/api/staff/reservations/").status_code == 403
    assert c.post("/api/staff/reservations/1/approve/", {}, format="json").status_code == 403


def test_reserved_status_cannot_be_hand_set_or_changed_while_held(lib, member, copy):
    c = as_user(lib, ["librarian"])
    other = more_copy(copy)
    assert c.patch(f"/api/staff/copies/{other.pk}/", {"status": "reserved"}, format="json").status_code == 400
    rsv.approve(rsv.request(member, copy.book_id).pk, lib, copy_id=copy.pk)
    r = c.patch(f"/api/staff/copies/{copy.pk}/", {"status": "available"}, format="json")
    assert r.status_code == 409
    copy.refresh_from_db()
    assert copy.status == "reserved"


def test_legacy_reserved_copy_can_be_released_by_staff(lib, copy):
    copy.status = "reserved"; copy.save()                  # hand-set before reservations existed
    assert as_user(lib, ["librarian"]).patch(f"/api/staff/copies/{copy.pk}/", {"status": "available"}, format="json").status_code == 200


def test_dashboard_reservation_counts(lib, member, copy):
    busy = Book.objects.create(title="Busy", isbn="b1")
    BookCopy.objects.create(book=busy, barcode="B1", branch=copy.branch, status="borrowed")
    rsv.request(member, busy.pk)                           # pending, nothing free
    other = make_profile("other")
    rsv.approve(rsv.request(other, copy.book_id).pk, lib)  # on hold
    d = as_user(lib, ["librarian"]).get("/api/staff/dashboard/").data
    assert (d["reservations_pending"], d["reservations_approvable"], d["reservations_ready"]) == (1, 0, 1)
