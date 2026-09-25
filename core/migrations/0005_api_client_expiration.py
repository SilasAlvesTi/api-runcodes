from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0004_allow_university_per_platform")]

    operations = [
        migrations.AddField(
            model_name="apiclient",
            name="expires_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
