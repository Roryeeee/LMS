from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("circulation", "0003_borrowrecord_renewal_count")]

    operations = [
        migrations.AddField(
            model_name="borrowrecord",
            name="overdue_notified_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
