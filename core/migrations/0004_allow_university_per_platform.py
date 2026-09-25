from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0003_institutional_structure"),
    ]

    operations = [
        migrations.AlterField(
            model_name="apiuniversity",
            name="legacy_university_id",
            field=models.IntegerField(),
        ),
    ]
