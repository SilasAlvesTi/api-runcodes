import secrets

from django.core.management.base import BaseCommand, CommandError

from core.models import ApiClient
from core.security import hash_api_key


class Command(BaseCommand):
    help = "Create an API client and store only the API key hash."

    def add_arguments(self, parser):
        parser.add_argument("--name", required=True, help="Client display name.")
        parser.add_argument("--api-key", help="Plain API key. If omitted, a random key is generated.")
        parser.add_argument("--inactive", action="store_true", help="Create the client as inactive.")

    def handle(self, *args, **options):
        api_key = options["api_key"] or secrets.token_urlsafe(32)
        api_key_hash = hash_api_key(api_key)

        if ApiClient.objects.filter(api_key_hash=api_key_hash).exists():
            raise CommandError("An API client with this key already exists.")

        client = ApiClient.objects.create(
            name=options["name"],
            api_key_hash=api_key_hash,
            active=not options["inactive"],
        )

        self.stdout.write(self.style.SUCCESS("Created API client {}".format(client.id)))
        self.stdout.write("Name: {}".format(client.name))
        self.stdout.write("Active: {}".format(client.active))
        self.stdout.write("API key: {}".format(api_key))
