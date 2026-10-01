from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("core", "0008_api_submission_content_sha256")]

    operations = [
        migrations.CreateModel(
            name="ApiActivityAttachment",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255)),
                (
                    "kind",
                    models.CharField(
                        choices=[("statement", "Statement attachment"), ("compilation", "Compilation file")],
                        max_length=20,
                    ),
                ),
                ("filename", models.CharField(max_length=150)),
                ("size_bytes", models.PositiveIntegerField()),
                ("content_sha256", models.CharField(max_length=64)),
                ("legacy_file_id", models.IntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "activity",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiactivity"),
                ),
            ],
            options={"db_table": "api_activity_attachments"},
        ),
        migrations.AddConstraint(
            model_name="apiactivityattachment",
            constraint=models.UniqueConstraint(
                fields=("activity", "external_id"), name="unique_api_attachment_id_per_activity"
            ),
        ),
        migrations.AddConstraint(
            model_name="apiactivityattachment",
            constraint=models.UniqueConstraint(
                fields=("activity", "kind", "filename"), name="unique_api_attachment_filename_per_kind"
            ),
        ),
    ]
