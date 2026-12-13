from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("replenishment", "0004_replenishmentalert"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="AlertReview",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reviewed_at", models.DateTimeField(auto_now_add=True)),
                ("alert", models.OneToOneField(to="replenishment.replenishmentalert", related_name="review", on_delete=models.PROTECT)),
                ("reviewer", models.ForeignKey(to=settings.AUTH_USER_MODEL, on_delete=models.PROTECT)),
                ("separate_request", models.OneToOneField(to="replenishment.replenishmentrequest", null=True, on_delete=models.PROTECT)),
            ],
            options={"abstract": False, "base_manager_name": "objects"},
        ),
        migrations.RunSQL(
            "CREATE TRIGGER alert_review_immutable BEFORE UPDATE OR DELETE ON replenishment_alertreview "
            "FOR EACH ROW EXECUTE FUNCTION preparation_history_immutable_fn()",
            "DROP TRIGGER alert_review_immutable ON replenishment_alertreview",
        ),
    ]
