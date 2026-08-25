from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="ApiParticipant",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255, unique=True)),
                ("display_name", models.CharField(max_length=255)),
                ("role", models.CharField(choices=[("student", "Student"), ("teacher", "Teacher")], max_length=20)),
                ("legacy_user_email", models.CharField(max_length=255, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"db_table": "api_participants"},
        ),
        migrations.CreateModel(
            name="ApiActivity",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255, unique=True)),
                ("title", models.CharField(max_length=255)),
                ("description", models.TextField(blank=True)),
                ("language", models.CharField(max_length=50)),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("legacy_course_id", models.IntegerField()),
                ("legacy_offering_id", models.IntegerField()),
                ("legacy_exercise_id", models.IntegerField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "creator",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to="core.apiparticipant",
                    ),
                ),
            ],
            options={"db_table": "api_activities"},
        ),
        migrations.CreateModel(
            name="ApiSubmission",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255, unique=True)),
                ("legacy_commit_id", models.IntegerField(unique=True)),
                ("filename", models.CharField(max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("activity", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiactivity")),
                ("participant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiparticipant")),
            ],
            options={"db_table": "api_submissions"},
        ),
        migrations.CreateModel(
            name="ApiTestCase",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("external_id", models.CharField(max_length=255)),
                ("legacy_exercise_case_id", models.IntegerField(unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("activity", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.apiactivity")),
            ],
            options={
                "db_table": "api_test_cases",
                "unique_together": {("activity", "external_id")},
            },
        ),
    ]
