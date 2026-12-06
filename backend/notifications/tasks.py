from smtplib import SMTPException
from celery import shared_task
from django.core.mail import send_mail

RETRY = dict(autoretry_for=(SMTPException, ConnectionError), retry_backoff=True, max_retries=5)


@shared_task(**RETRY)
def send_welcome_email(profile_id):
    from accounts.models import Profile
    p = Profile.objects.select_related("user").get(pk=profile_id)
    send_mail("Welcome to Ichangu Narayan Library",
              f"Hello {p.user.first_name or p.user.username},\n\nYour Ichangu Narayan Library membership is active. "
              "You can search the catalogue and borrow books at any branch.\n",
              None, [p.user.email])


@shared_task(**RETRY)
def send_staff_credentials_email(profile_id, temp_password):
    from accounts.models import Profile
    p = Profile.objects.select_related("user").get(pk=profile_id)
    send_mail("Your Ichangu Narayan Library staff account",
              f"Hello {p.user.first_name},\n\nA librarian account has been created for you.\n"
              f"Username: {p.user.email}\nTemporary password: {temp_password}\n\n"
              "You will be asked to change your password on first login.\n",
              None, [p.user.email])


@shared_task(**RETRY)
def send_due_reminder_email(loan_id):
    from circulation.models import BorrowRecord
    loan = BorrowRecord.objects.select_related("member__user", "copy__book").get(pk=loan_id)
    send_mail("Your book is due soon",
              f"'{loan.copy.book.title}' is due on {loan.due_date:%Y-%m-%d %H:%M} UTC. "
              "Please return or renew it to avoid fines.\n",
              None, [loan.member.user.email])


@shared_task(**RETRY)
def send_overdue_email(loan_id):
    from circulation.models import BorrowRecord
    loan = BorrowRecord.objects.select_related("member__user", "copy__book").get(pk=loan_id)
    if loan.returned_at:
        return
    send_mail("Your book is overdue",
              f"'{loan.copy.book.title}' was due on {loan.due_date:%Y-%m-%d} and is now overdue. "
              f"A fine of {loan.fine_amount} has started to build up. "
              "Please return it as soon as you can; overdue loans cannot be renewed and block new borrowing.\n",
              None, [loan.member.user.email])


@shared_task(**RETRY)
def send_password_reset_email(email, first_name, token):
    from django.conf import settings
    link = f"{settings.FRONTEND_URL}/reset?token={token}"
    send_mail("Reset your Ichangu Narayan Library password",
              f"Hello {first_name or 'there'},\n\nUse this link to choose a new password. It works once and expires in "
              f"{settings.PASSWORD_RESET_TTL_MINUTES} minutes:\n\n{link}\n\n"
              "If you did not ask for this, you can ignore this email.\n",
              None, [email])


@shared_task(**RETRY)
def send_reservation_ready_email(reservation_id):
    from circulation.models import Reservation
    r = Reservation.objects.select_related("member__user", "book", "copy__branch").get(pk=reservation_id)
    if not r.member.user.email or not r.copy:
        return
    send_mail("Your reserved book is ready",
              f"Hello {r.member.user.first_name or 'there'},\n\n\"{r.book.title}\" is being held for you at "
              f"{r.copy.branch.name} (barcode {r.copy.barcode}).\n"
              f"Please collect it by {r.expires_at:%d.%m.%Y}. After that the hold is released.\n",
              None, [r.member.user.email])


@shared_task(**RETRY)
def send_reservation_rejected_email(reservation_id):
    from circulation.models import Reservation
    r = Reservation.objects.select_related("member__user", "book").get(pk=reservation_id)
    if not r.member.user.email:
        return
    send_mail("About your reservation request",
              f"Hello {r.member.user.first_name or 'there'},\n\nWe could not reserve \"{r.book.title}\" for you this time."
              + (f"\n\nNote from the librarian: {r.note}" if r.note else "") + "\n",
              None, [r.member.user.email])
