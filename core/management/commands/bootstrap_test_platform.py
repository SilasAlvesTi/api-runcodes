import hashlib
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.management.base import CommandError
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
TEST_API_URL = "http://127.0.0.1:8000/api/v1"


def post_to_api(path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"X-API-Key": TEST_API_KEY, "X-Teacher-Token": TEST_TEACHER_TOKEN}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(TEST_API_URL + path, data=data, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise CommandError(
            "API rejected {}: {}".format(path, error.read().decode("utf-8"))
        )
    except URLError as error:
        raise CommandError("API is not available: {}".format(error.reason))


class Command(BaseCommand):
    help = "Create the minimum local data used by the FCTool test platform."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("The test platform bootstrap is available only in development mode.")
        university, _created = University.objects.get_or_create(
            abbreviation=TEST_UNIVERSITY_ABBREVIATION,
            name=TEST_UNIVERSITY_NAME,
            defaults={
                "student_identifier_text": "Matricula",
                "type": 1,
                "state": "SP",
            },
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
            defaults={"name": "FCTool test platform", "active": True},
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

        post_to_api("/system/storage/setup/")
        post_to_api(
            "/universities/",
            {
                "external_id": "fctool-test-university",
                "abbreviation": TEST_UNIVERSITY_ABBREVIATION,
                "name": TEST_UNIVERSITY_NAME,
                "student_identifier_text": "Matricula",
                "type": 1,
                "state": "SP",
            },
        )
        post_to_api(
            "/courses/",
            {
                "external_id": "fctool-demo-course",
                "university_id": "fctool-test-university",
                "code": "FTC101",
                "title": "Programacao FCTool",
            },
        )
        post_to_api(
            "/classes/",
            {
                "external_id": "fctool-demo-class",
                "course_id": "fctool-demo-course",
                "year": 2026,
                "term": 2,
                "classroom": "Turma de demonstracao",
                "end_date": "2026-12-31",
                "visible_to_enroll": False,
                "max_students": 40,
                "max_exercises": 20,
            },
        )
        post_to_api(
            "/participants/",
            {
                "external_id": "fctool-test-teacher",
                "university_id": "fctool-test-university",
                "display_name": "Mariana Costa",
                "role": "teacher",
                "runcodes_email": TEST_TEACHER_EMAIL,
            },
        )
        post_to_api(
            "/classes/fctool-demo-class/enrollments/",
            {"participant_id": "fctool-test-teacher", "role": "teacher"},
        )

        self.stdout.write(self.style.SUCCESS("FCTool test platform is ready."))
        self.stdout.write("URL: http://localhost:8081")
        self.stdout.write("API key: {}".format(TEST_API_KEY))
        self.stdout.write("Teacher token: {}".format(TEST_TEACHER_TOKEN))
        self.stdout.write("Teacher email: {}".format(TEST_TEACHER_EMAIL))
        self.stdout.write("Teacher password: {}".format(TEST_TEACHER_PASSWORD))
        self.stdout.write("Platform professor: professor / Professor123")
        self.stdout.write("Platform students: aluno1 or aluno2 / Aluno123 (created on first submission)")
