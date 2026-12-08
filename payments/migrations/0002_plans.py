from django.db import migrations


PLANS = [
    {"name": "Бесплатный", "slug": "free", "price": 0, "max_bots": 1, "max_blocks": 3},
    {"name": "Старт", "slug": "start", "price": 299, "max_bots": 3, "max_blocks": 10},
    {"name": "Про", "slug": "pro", "price": 799, "max_bots": 15, "max_blocks": 0},
]


def create_plans(apps, schema_editor):
    Plan = apps.get_model("payments", "Plan")
    for plan in PLANS:
        Plan.objects.get_or_create(slug=plan["slug"], defaults=plan)


def remove_plans(apps, schema_editor):
    Plan = apps.get_model("payments", "Plan")
    Plan.objects.filter(slug__in=[p["slug"] for p in PLANS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_plans, remove_plans),
    ]
