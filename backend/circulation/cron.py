"""Nightly job for Vercel Cron: one authenticated endpoint that runs everything Celery beat used to."""
import hmac
import logging

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from notifications.email import batch_connection
from .tasks import expire_reservations, mark_overdue_and_assess_fines, send_due_reminders

log = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def nightly(request):
    secret = settings.CRON_SECRET
    sent = request.headers.get("Authorization", "")
    if not secret or not hmac.compare_digest(sent, f"Bearer {secret}"):
        return JsonResponse({"detail": "Unauthorized"}, status=401)
    results = {}
    with batch_connection():
        # Order matters: fines first, then holds, then reminders. One failing step must not stop the rest.
        for name, fn in (("overdue_fines", mark_overdue_and_assess_fines), ("expired_reservations", expire_reservations),
                         ("due_reminders", send_due_reminders)):
            try:
                results[name] = fn()
            except Exception:  # noqa: BLE001
                log.exception("Nightly step %s failed", name)
                results[name] = "error"
    return JsonResponse(results, status=500 if "error" in results.values() else 200)
