from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("core", "0006_teacher_platform_credentials")]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    "ALTER TABLE api_activities DROP COLUMN IF EXISTS language",
                    "ALTER TABLE api_activities ADD COLUMN language varchar(50) NOT NULL DEFAULT ''",
                )
            ],
            state_operations=[
                migrations.RemoveField(model_name="apiactivity", name="language"),
            ],
        )
    ]
