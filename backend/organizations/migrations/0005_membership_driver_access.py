from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("organizations", "0004_query_indexes")]
    operations = [
        migrations.AddField(
            model_name="organizationmembership", name="driver_access",
            field=models.CharField(max_length=20, choices=[("vehicles", "Tylko pojazdy"), ("all", "Pojazdy i kierowcy")], default="all"),
        ),
        # Existing members retain driver access; future accounts default to vehicles only.
        migrations.AlterField(
            model_name="organizationmembership", name="driver_access",
            field=models.CharField(max_length=20, choices=[("vehicles", "Tylko pojazdy"), ("all", "Pojazdy i kierowcy")], default="vehicles"),
        ),
        migrations.AddField(
            model_name="organizationmembership", name="can_view_medical_dates",
            field=models.BooleanField(default=False),
        ),
    ]
