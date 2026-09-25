from django.db import migrations, models
import django.db.models.deletion


def discard_pre_release_api_mappings(apps, schema_editor):
    """The API was not released before the institutional model was introduced.

    Old mapping rows cannot be assigned a real university/class because the
    former contract did not carry that information. Only API-owned mapping
    rows are removed; no legacy Run.codes table is changed.
    """

    ApiSubmission = apps.get_model("core", "ApiSubmission")
    ApiTestCase = apps.get_model("core", "ApiTestCase")
    ApiActivity = apps.get_model("core", "ApiActivity")
    ApiParticipant = apps.get_model("core", "ApiParticipant")

    ApiSubmission.objects.all().delete()
    ApiTestCase.objects.all().delete()
    ApiActivity.objects.all().delete()
    ApiParticipant.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_api_clients"),
    ]

    operations = [
        migrations.CreateModel(
            name="ApiUniversity",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255)),
                ("legacy_university_id", models.IntegerField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient")),
            ],
            options={"db_table": "api_universities"},
        ),
        migrations.CreateModel(
            name="ApiCourse",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255)),
                ("legacy_course_id", models.IntegerField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient")),
                ("university", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiuniversity")),
            ],
            options={"db_table": "api_courses"},
        ),
        migrations.CreateModel(
            name="ApiClass",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255)),
                ("legacy_offering_id", models.IntegerField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient")),
                ("course", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apicourse")),
            ],
            options={"db_table": "api_classes"},
        ),
        migrations.AddField(
            model_name="apiparticipant",
            name="university",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, to="core.apiuniversity"),
        ),
        migrations.CreateModel(
            name="ApiEnrollment",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "role",
                    models.CharField(
                        choices=[("student", "Student"), ("assistant", "Assistant"), ("teacher", "Teacher")],
                        max_length=20,
                    ),
                ),
                ("legacy_enrollment_id", models.IntegerField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("classroom", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclass")),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclient")),
                ("participant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiparticipant")),
            ],
            options={"db_table": "api_enrollments"},
        ),
        migrations.AddField(
            model_name="apiactivity",
            name="classroom",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to="core.apiclass"),
        ),
        migrations.RunPython(discard_pre_release_api_mappings, migrations.RunPython.noop),
        migrations.RunSQL("SET CONSTRAINTS ALL IMMEDIATE", migrations.RunSQL.noop),
        migrations.AlterField(
            model_name="apiparticipant",
            name="university",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.apiuniversity"),
        ),
        migrations.AlterField(
            model_name="apiactivity",
            name="classroom",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiclass"),
        ),
        migrations.RemoveField(model_name="apiactivity", name="legacy_course_id"),
        migrations.RemoveField(model_name="apiactivity", name="legacy_offering_id"),
        migrations.AddConstraint(
            model_name="apiuniversity",
            constraint=models.UniqueConstraint(fields=("client", "external_id"), name="unique_api_university_per_client"),
        ),
        migrations.AddConstraint(
            model_name="apicourse",
            constraint=models.UniqueConstraint(fields=("client", "external_id"), name="unique_api_course_per_client"),
        ),
        migrations.AddConstraint(
            model_name="apiclass",
            constraint=models.UniqueConstraint(fields=("client", "external_id"), name="unique_api_class_per_client"),
        ),
        migrations.AddConstraint(
            model_name="apienrollment",
            constraint=models.UniqueConstraint(
                fields=("classroom", "participant"), name="unique_api_enrollment_per_class_participant"
            ),
        ),
    ]
