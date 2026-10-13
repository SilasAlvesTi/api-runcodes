import hashlib

from django.db import migrations


def disable_development_key(apps, schema_editor):
    ApiClient = apps.get_model("core", "ApiClient")

    key_hash = hashlib.sha256(
        b"dev-api-key"
    ).hexdigest()

    ApiClient.objects.using(
        schema_editor.connection.alias
    ).filter(
        api_key_hash=key_hash
    ).update(
        active=False
    )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_api_activity_attachments"),
    ]

    operations = [
        migrations.RunPython(
            disable_development_key,
            migrations.RunPython.noop,
        ),
    ]
