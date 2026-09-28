from django.db.models import Q
from django.utils import timezone
from rest_framework.permissions import BasePermission

from .models import ApiClient, Enrollment, TeacherPlatformCredential, User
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

        api_client = (
            ApiClient.objects.filter(api_key_hash=hash_api_key(received_key), active=True)
            .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()))
            .first()
        )
        if api_client:
            request.api_client = api_client
            return True

        return False


class HasTeacherToken(BasePermission):
    message = "Invalid, inactive, or mismatched teacher token."

    def has_permission(self, request, view):
        if request.method == "OPTIONS" or getattr(view, "allow_unauthenticated", False):
            return True
        if getattr(view, "platform_token_only", False):
            return True

        received_token = request.headers.get("X-Teacher-Token")
        api_client = getattr(request, "api_client", None)
        if not received_token or api_client is None:
            return False
        credential = TeacherPlatformCredential.objects.filter(
            platform=api_client,
            token_hash=hash_api_key(received_token),
            active=True,
        ).first()
        if credential is None:
            return False
        teacher = User.objects.filter(
            email__iexact=credential.teacher_email, confirmed=True, type=Enrollment.ROLE_PROFESSOR
        ).first()
        if teacher is None:
            return False
        request.teacher_credential = credential
        request.runcodes_teacher = teacher
        return True
