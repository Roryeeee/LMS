from datetime import timedelta

import pytest
from freezegun import freeze_time
from rest_framework.test import APIClient

from circulation import services

pytestmark = pytest.mark.django_db(transaction=True)


def test_cron_requires_the_secret(settings):
    settings.CRON_SECRET = "s3cret"
    c = APIClient()
    assert c.get("/api/cron/nightly").status_code == 401
    assert c.get("/api/cron/nightly", HTTP_AUTHORIZATION="Bearer wrong").status_code == 401
    settings.CRON_SECRET = ""  # unset secret must not mean "open"
    assert c.get("/api/cron/nightly", HTTP_AUTHORIZATION="Bearer ").status_code == 401


def test_cron_runs_the_nightly_jobs(staff, member, copy, settings, mailoutbox):
    settings.CRON_SECRET = "s3cret"
    loan = services.checkout("C1", member.pk, staff)
    mailoutbox.clear()
    with freeze_time(loan.due_date - timedelta(hours=40)):
        r = APIClient().get("/api/cron/nightly", HTTP_AUTHORIZATION="Bearer s3cret")
    assert r.status_code == 200 and r.json() == {"overdue_fines": 0, "expired_reservations": 0, "due_reminders": 1}
    assert [m.subject for m in mailoutbox] == ["Your book is due soon"]
    with freeze_time(loan.due_date + timedelta(days=2, hours=1)):
        r = APIClient().get("/api/cron/nightly", HTTP_AUTHORIZATION="Bearer s3cret")
    assert r.json()["overdue_fines"] == 1 and mailoutbox[-1].subject == "Your book is overdue"


def test_cron_reports_a_failing_step_but_runs_the_rest(settings, monkeypatch):
    settings.CRON_SECRET = "s3cret"
    monkeypatch.setattr("circulation.cron.mark_overdue_and_assess_fines", lambda: 1 / 0)
    r = APIClient().get("/api/cron/nightly", HTTP_AUTHORIZATION="Bearer s3cret")
    assert r.status_code == 500 and r.json()["overdue_fines"] == "error" and r.json()["due_reminders"] == 0
