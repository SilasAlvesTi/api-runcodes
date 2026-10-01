from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0007_remove_api_activity_language")]

    operations = [
        migrations.AddField(
            model_name="apisubmission",
            name="content_sha256",
            field=models.CharField(default="", max_length=64),
        ),
    ]
