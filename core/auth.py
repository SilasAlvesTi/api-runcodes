from rest_framework.permissions import BasePermission

from .models import ApiClient
from .security import hash_api_key


class HasApiKey(BasePermission):
    message = "Invalid or missing API key."

    def has_permission(self, request, view):
        if request.method == "OPTIONS":
            return True

        if getattr(view, "allow_unauthenticated", False):
            return True

        received_key = request.headers.get("X-API-Key")
        if not received_key:
            return False

        api_client = ApiClient.objects.filter(api_key_hash=hash_api_key(received_key), active=True).first()
        if api_client:
            request.api_client = api_client
            return True

        return False
