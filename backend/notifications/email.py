"""Template-based email. Sends happen inline (no Celery): `notify` runs them after the DB commit
and never raises, so an SMTP outage cannot undo a loan, a payment or a decision."""
import logging
from contextlib import contextmanager

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import transaction
from django.template.loader import render_to_string

log = logging.getLogger(__name__)

SUBJECTS = {
    "welcome": "Welcome to {library_name}",
    "staff_credentials": "Your {library_name} staff account",
    "password_reset": "Reset your {library_name} password",
    "password_changed": "Your {library_name} password was changed",
    "loan_receipt": "You borrowed “{title}”",
    "return_receipt": "Thanks for returning “{title}”",
    "loan_renewed": "“{title}” has been renewed",
    "due_reminder": "Your book is due soon",
    "overdue": "Your book is overdue",
    "reservation_ready": "Your reserved book is ready",
    "reservation_rejected": "About your reservation request",
    "reservation_expired": "Your reservation has expired",
    "payment_receipt": "Receipt: {kind_label} of {amount}",
    "account_status": "Your {library_name} membership has been {status_word}",
}

_batch = {"connection": None}


@contextmanager
def batch_connection():
    """Reuse one SMTP connection for a burst of mails (the nightly job)."""
    conn = get_connection()
    try:
        conn.open()
    except Exception:  # noqa: BLE001
        log.exception("Could not open the mail connection")
        conn = None
    _batch["connection"] = conn
    try:
        yield
    finally:
        _batch["connection"] = None
        if conn:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass


def send_templated(name, to, context):
    if not to:
        return 0
    ctx = {"library_name": settings.LIBRARY_NAME, "frontend_url": settings.FRONTEND_URL,
           "support_email": settings.SUPPORT_EMAIL, **context}
    subject = SUBJECTS[name].format(**ctx)
    text = render_to_string(f"emails/{name}.txt", ctx)
    html = render_to_string(f"emails/{name}.html", ctx)
    msg = EmailMultiAlternatives(subject, text, None, [to] if isinstance(to, str) else list(to),
                                 connection=_batch["connection"])
    msg.attach_alternative(html, "text/html")
    return msg.send()


def notify(fn, *args):
    """Run a notification task after the surrounding transaction commits. Failures are logged only."""
    def run():
        try:
            fn(*args)
        except Exception:  # noqa: BLE001
            log.exception("Could not send %s", getattr(fn, "__name__", fn))
    transaction.on_commit(run)
