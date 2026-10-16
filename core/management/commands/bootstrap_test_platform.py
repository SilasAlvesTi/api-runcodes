import hashlib

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import ApiClient, TeacherPlatformCredential, University, User
from core.security import hash_api_key


TEST_API_KEY = "dev-api-key"
TEST_TEACHER_TOKEN = "dev-teacher-token"
TEST_UNIVERSITY_ABBREVIATION = "FCTEST"
TEST_UNIVERSITY_NAME = "Universidade de Teste FCTool"
TEST_TEACHER_EMAIL = "professor.fctool@example.test"
TEST_TEACHER_PASSWORD = "FCTool123"
CAKE_SECURITY_SALT = "75581170ffc0cc5ae2d7c2823fe21d6a77bbefb90d141c2765d37ab24f7702dc"


class Command(BaseCommand):
    help = "Create local credentials for the FCTool test platform without creating academic records."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("The test platform bootstrap is available only in development mode.")

        university, _created = University.objects.get_or_create(
            abbreviation=TEST_UNIVERSITY_ABBREVIATION,
            name=TEST_UNIVERSITY_NAME,
            defaults={"student_identifier_text": "Matricula", "type": 1, "state": "SP"},
        )
        User.objects.update_or_create(
            email=TEST_TEACHER_EMAIL,
            defaults={
                "name": "Mariana Costa",
                "password": hashlib.sha1(
                    (CAKE_SECURITY_SALT + TEST_TEACHER_PASSWORD).encode("utf-8")
                ).hexdigest(),
                "type": 2,
                "creation": timezone.now(),
                "confirmed": True,
                "university_id": university.id,
                "identifier": "999999",
                "source": 0,
            },
        )
        api_client, _created = ApiClient.objects.update_or_create(
            api_key_hash=hash_api_key(TEST_API_KEY),
            defaults={"name": "FCTool test platform", "active": True, "expires_at": None},
        )
        TeacherPlatformCredential.objects.update_or_create(
            platform=api_client,
            teacher_email=TEST_TEACHER_EMAIL,
            defaults={
                "label": "Credencial de desenvolvimento FCTool",
                "token_hash": hash_api_key(TEST_TEACHER_TOKEN),
                "active": True,
                "revoked_at": None,
            },
        )

        self.stdout.write(self.style.SUCCESS("FCTool credentials are ready."))
        self.stdout.write("URL: http://localhost:8081")
        self.stdout.write("Teacher Run.codes: {} / {}".format(TEST_TEACHER_EMAIL, TEST_TEACHER_PASSWORD))
        self.stdout.write("Platform professor: professor / Professor123")
        self.stdout.write("Platform students: aluno1 or aluno2 / Aluno123")
        self.stdout.write(
            "Next step: register a course as administrator, then create a class in FCTool or in Run.codes."
        )
