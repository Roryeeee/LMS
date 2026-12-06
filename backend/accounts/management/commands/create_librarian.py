from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Profile


class Command(BaseCommand):
    help = "Create a librarian (staff) account, or promote an existing one. Use it once to create the first librarian."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--first", default="")
        parser.add_argument("--last", default="")
        parser.add_argument("--password", help="Omit to be prompted (recommended).")

    def handle(self, *args, email, first, last, password, **opts):
        User = get_user_model()
        email = email.lower()
        password = password or getpass("Password: ")
        try:
            validate_password(password)
        except ValidationError as e:
            raise CommandError(" ".join(e.messages))
        with transaction.atomic():
            user, created = User.objects.get_or_create(username=email, defaults={
                "email": email, "first_name": first, "last_name": last})
            user.set_password(password)
            user.save()
            Profile.objects.update_or_create(user=user, defaults={"role": Profile.Role.LIBRARIAN, "must_change_password": False})
        self.stdout.write(self.style.SUCCESS(f"{'Created' if created else 'Updated'} librarian {email}"))
