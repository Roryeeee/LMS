import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_passwordresettoken_payment"),
        ("catalog", "0001_initial"),
        ("circulation", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Reservation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("pending", "Pending"), ("approved", "Approved"), ("collected", "Collected"), ("rejected", "Rejected"), ("cancelled", "Cancelled"), ("expired", "Expired")], default="pending", max_length=20)),
                ("requested_at", models.DateTimeField(auto_now_add=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                ("expires_at", models.DateTimeField(blank=True, null=True)),
                ("note", models.CharField(blank=True, max_length=300)),
                ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reservations", to="catalog.book")),
                ("copy", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reservations", to="catalog.bookcopy")),
                ("decided_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="decided_reservations", to="accounts.profile")),
                ("loan", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reservation", to="circulation.borrowrecord")),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reservations", to="accounts.profile")),
            ],
        ),
        migrations.AddIndex(
            model_name="reservation",
            index=models.Index(fields=["status", "expires_at"], name="res_status_expires_idx"),
        ),
        migrations.AddConstraint(
            model_name="reservation",
            constraint=models.UniqueConstraint(condition=models.Q(("status__in", ["pending", "approved"])), fields=("member", "book"), name="one_active_reservation_per_member_book"),
        ),
        migrations.AddConstraint(
            model_name="reservation",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "approved")), fields=("copy",), name="one_approved_reservation_per_copy"),
        ),
    ]
