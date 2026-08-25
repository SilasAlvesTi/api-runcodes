import hashlib

from django.db import migrations, models
import django.db.models.deletion


def hash_api_key(api_key):
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def create_default_client(apps, schema_editor):
    ApiClient = apps.get_model("core", "ApiClient")
    ApiParticipant = apps.get_model("core", "ApiParticipant")
    ApiActivity = apps.get_model("core", "ApiActivity")
    ApiSubmission = apps.get_model("core", "ApiSubmission")

    client, _created = ApiClient.objects.get_or_create(
        api_key_hash=hash_api_key("dev-api-key"),
        defaults={"name": "Local development", "active": True},
    )
    ApiParticipant.objects.filter(client__isnull=True).update(client=client)
    ApiActivity.objects.filter(client__isnull=True).update(client=client)
    ApiSubmission.objects.filter(client__isnull=True).update(client=client)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_api_v1_mappings"),
    ]

    operations = [
        migrations.CreateModel(
            name="ApiClient",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255)),
                ("api_key_hash", models.CharField(max_length=64, unique=True)),
                ("active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "api_clients"},
        ),
        migrations.AddField(
            model_name="apiactivity",
            name="client",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to="core.apiclient"),
        ),
        migrations.AddField(
            model_name="apiparticipant",
            name="client",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to="core.apiclient"),
        ),
        migrations.AddField(
            model_name="apisubmission",
            name="client",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to="core.apiclient"),
        ),
        migrations.RunPython(create_default_client, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="apiactivity",
            name="external_id",
            field=models.CharField(max_length=255),
        ),
        migrations.AlterField(
            model_name="apiparticipant",
            name="external_id",
            field=models.CharField(max_length=255),
        ),
        migrations.AlterField(
            model_name="apisubmission",
            name="external_id",
            field=models.CharField(max_length=255),
        ),
        migrations.AlterField(
            model_name="apiactivity",
            name="client",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient"),
        ),
        migrations.AlterField(
            model_name="apiparticipant",
            name="client",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient"),
        ),
        migrations.AlterField(
            model_name="apisubmission",
            name="client",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient"),
        ),
        migrations.AddConstraint(
            model_name="apiactivity",
            constraint=models.UniqueConstraint(fields=("client", "external_id"), name="unique_api_activity_per_client"),
        ),
        migrations.AddConstraint(
            model_name="apiparticipant",
            constraint=models.UniqueConstraint(
                fields=("client", "external_id"), name="unique_api_participant_per_client"
            ),
        ),
        migrations.AddConstraint(
            model_name="apisubmission",
            constraint=models.UniqueConstraint(fields=("client", "external_id"), name="unique_api_submission_per_client"),
        ),
    ]
