from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_passwordresettoken_payment")]

    operations = [
        migrations.AddField(
            model_name="payment",
            name="kind",
            field=models.CharField(choices=[("payment", "Payment"), ("waiver", "Waiver")], default="payment", max_length=10),
        ),
        migrations.AddField(
            model_name="payment",
            name="reason",
            field=models.CharField(blank=True, max_length=200),
        ),
    ]
