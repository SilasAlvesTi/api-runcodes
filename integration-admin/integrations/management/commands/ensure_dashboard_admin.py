from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create or update the administrative dashboard account from environment variables."

    def handle(self, *args, **options):
        user_model = get_user_model()
        user, _created = user_model.objects.get_or_create(username=settings.DASHBOARD_ADMIN_USERNAME)
        user.is_staff = True
        user.is_superuser = True
        user.set_password(settings.DASHBOARD_ADMIN_PASSWORD)
        user.save()
        self.stdout.write(self.style.SUCCESS("Dashboard administrator is ready."))
