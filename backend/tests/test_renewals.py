from datetime import timedelta

import pytest

from circulation import reservations as rsv, services
from circulation.models import BorrowRecord
from tests.conftest import as_user, make_profile

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def loan(staff, member, copy):
    return services.checkout("C1", member.pk, staff)


def test_renew_extends_due_date_and_counts(loan, member):
    old = loan.due_date
    out = services.renew(loan.pk, member=member)
    assert out.due_date == old + timedelta(days=14) and out.renewal_count == 1


def test_renewal_limit(loan, member):
    services.renew(loan.pk, member=member)
    services.renew(loan.pk, member=member)
    with pytest.raises(services.RenewalRefused):
        services.renew(loan.pk, member=member)


def test_overdue_and_returned_loans_cannot_renew(staff, loan, member):
    BorrowRecord.objects.filter(pk=loan.pk).update(due_date=loan.due_date - timedelta(days=30), status="overdue")
    with pytest.raises(services.RenewalRefused):
        services.renew(loan.pk, member=member)
    services.return_copy("C1", staff)
    with pytest.raises(services.RenewalRefused):
        services.renew(loan.pk, member=member)


def test_other_members_pending_request_blocks_renewal(loan, member, copy):
    other = make_profile("other")
    rsv.request(other, copy.book_id)
    with pytest.raises(services.RenewalRefused):
        services.renew(loan.pk, member=member)


def test_member_cannot_renew_someone_elses_loan(loan):
    other = make_profile("other")
    with pytest.raises(services.CirculationError):
        services.renew(loan.pk, member=other)


def test_renew_endpoints(loan, member, staff):
    r = as_user(member, ["member"]).post(f"/api/me/loans/{loan.pk}/renew/")
    assert r.status_code == 200 and r.json()["renewals_left"] == 1
    r = as_user(staff, ["librarian"]).post(f"/api/staff/loans/{loan.pk}/renew/")
    assert r.status_code == 200 and r.json()["renewals_left"] == 0
    r = as_user(member, ["member"]).post(f"/api/me/loans/{loan.pk}/renew/")
    assert r.status_code == 409
    assert as_user(member, ["member"]).post(f"/api/staff/loans/{loan.pk}/renew/").status_code == 403
