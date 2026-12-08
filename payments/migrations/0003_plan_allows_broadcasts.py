from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0002_plans"),
    ]

    operations = [
        migrations.AddField(
            model_name="plan",
            name="allows_broadcasts",
            field=models.BooleanField(default=False, verbose_name="Рассылки"),
        ),
        migrations.RunSQL(
            "UPDATE payments_plan SET allows_broadcasts = TRUE WHERE slug IN ('start', 'pro')",
            "UPDATE payments_plan SET allows_broadcasts = FALSE",
        ),
    ]
