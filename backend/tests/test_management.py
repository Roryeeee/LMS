from decimal import Decimal

import pytest

from catalog.models import Branch
from circulation import services
from tests.conftest import as_user, make_profile

pytestmark = pytest.mark.django_db


@pytest.fixture
def lib(db):
    return make_profile("lib", "librarian")


def test_dashboard_counts(lib, member, copy):
    services.checkout("C1", member.pk, lib)
    r = as_user(lib, ["librarian"]).get("/api/staff/dashboard/")
    assert r.status_code == 200
    d = r.data
    assert (d["loans_today"], d["active_loans"], d["overdue"], d["members"]) == (1, 1, 0, 1)
    assert (d["copies_total"], d["copies_available"]) == (1, 0)
    assert d["recent"][0]["kind"] == "issued" and d["recent"][0]["title"] == "Dune"


def test_dashboard_is_staff_only(member):
    assert as_user(member, ["member"]).get("/api/staff/dashboard/").status_code == 403


def test_member_list_search_and_filter(lib):
    make_profile("alice"); make_profile("bob", is_suspended=True)
    c = as_user(lib, ["librarian"])
    assert c.get("/api/staff/members/?q=ali").data["count"] == 1
    assert [m["email"] for m in c.get("/api/staff/members/?suspended=true").data["results"]] == ["bob@x.com"]


def test_member_patch_limits_editable_fields(lib, member):
    c = as_user(lib, ["librarian"])
    r = c.patch(f"/api/staff/members/{member.pk}/", {"is_suspended": True, "max_active_loans": 2,
                                                     "outstanding_fines": "0", "role": "librarian"}, format="json")
    member.refresh_from_db()
    assert r.status_code == 200 and member.is_suspended and member.max_active_loans == 2 and member.role == "member"
    assert as_user(member, ["member"]).patch(f"/api/staff/members/{member.pk}/", {}, format="json").status_code == 403


def test_suspended_member_cannot_borrow(lib, member, copy):
    member.is_suspended = True; member.save()
    with pytest.raises(services.MemberNotEligible):
        services.checkout("C1", member.pk, lib)


def test_payment_reduces_balance_never_below_zero(lib, member):
    member.outstanding_fines = Decimal("5.00"); member.save()
    c = as_user(lib, ["librarian"])
    r = c.post(f"/api/staff/members/{member.pk}/payments/", {"amount": "2.00"}, format="json")
    assert r.status_code == 200 and Decimal(r.data["outstanding_fines"]) == Decimal("3.00")
    r = c.post(f"/api/staff/members/{member.pk}/payments/", {"amount": "99.00"}, format="json")
    assert Decimal(r.data["outstanding_fines"]) == Decimal("0.00")
    assert c.post(f"/api/staff/members/{member.pk}/payments/", {"amount": "1.00"}, format="json").status_code == 400
    assert c.post(f"/api/staff/members/{member.pk}/payments/", {"amount": "-1"}, format="json").status_code == 400
    assert member.payments.count() == 2


def test_member_loans_for_staff(lib, member, copy):
    services.checkout("C1", member.pk, lib)
    r = as_user(lib, ["librarian"]).get(f"/api/staff/members/{member.pk}/loans/")
    assert r.status_code == 200 and r.data["count"] == 1


def test_branch_crud_and_guarded_delete(lib, copy):
    c = as_user(lib, ["librarian"])
    r = c.post("/api/staff/branches/", {"name": "North", "address": "1 High St"}, format="json")
    assert r.status_code == 201
    assert c.delete(f"/api/staff/branches/{r.data['id']}/").status_code == 204
    held = Branch.objects.get(name="Main")
    r = c.delete(f"/api/staff/branches/{held.pk}/")
    assert r.status_code == 409 and Branch.objects.filter(pk=held.pk).exists()
    listed = {b["name"]: b["copy_count"] for b in c.get("/api/staff/branches/").data}
    assert listed["Main"] == 1


def test_inventory_search_by_barcode_or_title(lib, copy):
    c = as_user(lib, ["librarian"])
    assert c.get("/api/staff/copies/?q=dune").data["count"] == 1
    assert c.get("/api/staff/copies/?q=C1").data["results"][0]["book_title"] == "Dune"
    assert c.get("/api/staff/copies/?q=nothing").data["count"] == 0
    assert c.get("/api/staff/copies/?status=borrowed").data["count"] == 0


def test_me_includes_roles(lib):
    r = as_user(lib, ["librarian", "member"]).get("/api/me/")
    assert sorted(r.data["roles"]) == ["librarian", "member"] and r.data["first_name"] == ""


def test_waiver_needs_reason_and_is_listed_for_member(lib, member):
    member.outstanding_fines = Decimal("5.00"); member.save()
    c = as_user(lib, ["librarian"])
    url = f"/api/staff/members/{member.pk}/waivers/"
    assert c.post(url, {"amount": "2.00"}, format="json").status_code == 400       # reason required
    r = c.post(url, {"amount": "2.00", "reason": "Library closed for flood"}, format="json")
    assert r.status_code == 200 and r.json()["outstanding_fines"] == "3.00"
    c.post(f"/api/staff/members/{member.pk}/payments/", {"amount": "1.00"}, format="json")
    mine = as_user(member, ["member"]).get("/api/me/payments/").json()["results"]
    assert [(p["kind"], p["amount"]) for p in mine] == [("payment", "1.00"), ("waiver", "2.00")]
    assert mine[1]["reason"] == "Library closed for flood"
    staff_view = c.get(f"/api/staff/members/{member.pk}/payments/history/")
    assert staff_view.status_code == 200 and len(staff_view.json()["results"]) == 2
    assert as_user(member, ["member"]).post(url, {"amount": "1", "reason": "x"}, format="json").status_code == 403
