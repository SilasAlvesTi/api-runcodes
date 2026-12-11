"""Contract test for the complete platform -> Run.codes evaluation flow.

The Django test runner creates an isolated database. The legacy models are
unmanaged, so this test creates their minimal tables only in that database.
External storage and the asynchronous compiler are simulated at their boundary.
"""

from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import (
    AllowedFile,
    AllowedFilesExercise,
    ApiActivity,
    ApiActivityAttachment,
    ApiClient,
    ApiClass,
    ApiEnrollment,
    ApiParticipant,
    ApiSubmission,
    Commit,
    CommitExerciseCase,
    CompilationFile,
    Course,
    Enrollment,
    Exercise,
    ExerciseCase,
    ExerciseFile,
    Offering,
    TeacherPlatformCredential,
    University,
    User,
)
from core.security import hash_api_key


LEGACY_TABLES = (
    University,
    Course,
    Offering,
    User,
    Enrollment,
    AllowedFile,
    Exercise,
    AllowedFilesExercise,
    ExerciseCase,
    ExerciseFile,
    CompilationFile,
    Commit,
    CommitExerciseCase,
)


class CompleteIntegrationFlowTest(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with connection.schema_editor() as editor:
            for model in LEGACY_TABLES:
                editor.create_model(model)

    @classmethod
    def tearDownClass(cls):
        try:
            with connection.schema_editor() as editor:
                for model in reversed(LEGACY_TABLES):
                    editor.delete_model(model)
        finally:
            super().tearDownClass()

    def setUp(self):
        # Django's flush skips unmanaged legacy tables between TransactionTestCase methods.
        for model in reversed(LEGACY_TABLES):
            model.objects.all().delete()
        self.http = APIClient()
        self.platform_token = "test-platform-token"
        self.teacher_token = "test-teacher-token"
        self.platform_headers = {"HTTP_X_API_KEY": self.platform_token}
        self.teacher_headers = {
            **self.platform_headers,
            "HTTP_X_TEACHER_TOKEN": self.teacher_token,
        }

        platform = ApiClient.objects.create(
            name="Test platform",
            api_key_hash=hash_api_key(self.platform_token),
            active=True,
        )
        TeacherPlatformCredential.objects.create(
            platform=platform,
            teacher_email="professor@example.test",
            token_hash=hash_api_key(self.teacher_token),
            active=True,
        )
        university = University.objects.create(
            abbreviation="TEST",
            name="Test University",
            type=1,
            state="SP",
        )
        course = Course.objects.create(
            code="EDA101", title="Estruturas de Dados", university_id=university.id
        )
        self.offering = Offering.objects.create(
            course_id=course.id,
            year=0,
            term=0,
            classroom="Turma A",
            end_date=(timezone.now() + timedelta(days=90)).date(),
            visible_to_enroll=False,
            max_students=40,
            max_exercises=20,
        )
        User.objects.create(
            email="professor@example.test",
            name="Professora de Teste",
            password="unused-in-api",
            type=Enrollment.ROLE_PROFESSOR,
            creation=timezone.now(),
            confirmed=True,
            university_id=university.id,
            source=0,
        )
        Enrollment.objects.create(
            offering_id=self.offering.id,
            user_email="professor@example.test",
            role=Enrollment.ROLE_PROFESSOR,
            banned=False,
        )
        AllowedFile.objects.create(
            name="Python 3",
            extension="py",
            compilable=True,
            available=True,
        )

    def prepare_activity(self, *, starts_at=None, ends_at=None, with_case=True):
        linked = self.http.post(
            "/api/v1/runcodes/classes/link/",
            {"runcodes_class_id": self.offering.id},
            format="json",
            **self.teacher_headers,
        )
        self.assertEqual(linked.status_code, 201, linked.data)
        payload = {
            "external_id": "activity-1",
            "class_id": linked.data["class"]["external_id"],
            "title": "Soma de dois números",
            "allowed_files": ["py"],
            "starts_at": (starts_at or timezone.now() - timedelta(hours=1)).isoformat(),
            "ends_at": (ends_at or timezone.now() + timedelta(days=1)).isoformat(),
        }
        activity = self.http.post(
            "/api/v1/activities/", payload, format="json", **self.teacher_headers
        )
        self.assertEqual(activity.status_code, 201, activity.data)
        if with_case:
            with patch("core.serializers.StorageService"):
                case = self.http.post(
                    "/api/v1/activities/activity-1/test-cases/",
                    {"external_id": "case-1", "input": "2 3\n", "expected_output": "5\n"},
                    format="json",
                    **self.platform_headers,
                )
            self.assertEqual(case.status_code, 201, case.data)
        return payload

    def submit(self, external_id="submission-1", content=b"print(5)\n", participant_name="Ana Beatriz Lima"):
        payload = {
            "external_id": external_id,
            "activity_id": "activity-1",
            "participant_id": "student-1",
            "file": SimpleUploadedFile("solution.py", content),
        }
        if participant_name is not None:
            payload["participant_name"] = participant_name
        return self.http.post(
            "/api/v1/submissions/", payload, format="multipart", **self.platform_headers
        )

    def test_create_class_in_shared_portal_tables_and_retry(self):
        course = Course.objects.get(code="EDA101")
        courses = self.http.get("/api/v1/runcodes/courses/", **self.teacher_headers)
        self.assertEqual(courses.status_code, 200)
        self.assertEqual(courses.data["courses"], [
            {"course_id": course.id, "code": course.code, "title": course.title}
        ])
        self.assertEqual(
            self.http.get("/api/v1/runcodes/courses/", **self.platform_headers).status_code,
            403,
        )

        payload = {
            "external_id": "platform:class:eda-b",
            "course_id": course.id,
            "classroom": "Turma B",
            "end_date": (timezone.now() + timedelta(days=120)).date().isoformat(),
        }
        response = self.http.post(
            "/api/v1/runcodes/classes/", payload, format="json", **self.teacher_headers
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["class"]["external_id"], payload["external_id"])
        self.assertEqual(response.data["runcodes_class"]["university_id"], course.university_id)
        offering = Offering.objects.get(id=response.data["runcodes_class"]["runcodes_class_id"])
        self.assertEqual((offering.course_id, offering.year, offering.term), (course.id, 0, 0))
        self.assertEqual(offering.classroom, "Turma B")
        self.assertEqual(offering.end_date.isoformat(), payload["end_date"])
        self.assertTrue(offering.visible_to_enroll)
        self.assertEqual(len(offering.enrollment_code), 4)
        self.assertEqual(response.data["runcodes_class"]["enrollment_code"], offering.enrollment_code)
        self.assertTrue(Enrollment.objects.filter(
            offering_id=offering.id,
            user_email="professor@example.test",
            role=Enrollment.ROLE_PROFESSOR,
            banned=False,
        ).exists())
        self.assertTrue(ApiClass.objects.filter(
            external_id=payload["external_id"], legacy_offering_id=offering.id
        ).exists())
        classes = self.http.get("/api/v1/runcodes/classes/", **self.teacher_headers)
        created_class = next(item for item in classes.data["classes"] if item["runcodes_class_id"] == offering.id)
        self.assertTrue(created_class["linked"])
        self.assertEqual(created_class["class_id"], payload["external_id"])
        self.assertEqual(created_class["university_id"], course.university_id)
        self.assertEqual(created_class["enrollment_code"], offering.enrollment_code)

        retry = self.http.post(
            "/api/v1/runcodes/classes/", payload, format="json", **self.teacher_headers
        )
        self.assertEqual(retry.status_code, 200, retry.data)
        self.assertEqual(retry.data, response.data)
        self.assertEqual(Offering.objects.count(), 2)

        changed = {**payload, "classroom": "Outro nome"}
        conflict = self.http.post(
            "/api/v1/runcodes/classes/", changed, format="json", **self.teacher_headers
        )
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(Offering.objects.count(), 2)

        duplicate = {**payload, "external_id": "platform:class:duplicate"}
        duplicate_response = self.http.post(
            "/api/v1/runcodes/classes/", duplicate, format="json", **self.teacher_headers
        )
        self.assertEqual(duplicate_response.status_code, 400)
        self.assertEqual(Offering.objects.count(), 2)

    def test_create_class_rejects_other_university_or_missing_teacher_token(self):
        other_university = University.objects.create(
            abbreviation="OTHER", name="Other University", type=1, state="SP"
        )
        other_course = Course.objects.create(
            code="OTHER101", title="Other course", university_id=other_university.id
        )
        payload = {
            "external_id": "platform:class:other",
            "course_id": other_course.id,
            "classroom": "Turma A",
            "end_date": (timezone.now() + timedelta(days=120)).date().isoformat(),
        }
        self.assertEqual(
            self.http.post(
                "/api/v1/runcodes/classes/", payload, format="json", **self.platform_headers
            ).status_code,
            403,
        )
        response = self.http.post(
            "/api/v1/runcodes/classes/", payload, format="json", **self.teacher_headers
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Offering.objects.count(), 1)
        courses = self.http.get("/api/v1/runcodes/courses/", **self.teacher_headers)
        self.assertNotIn(other_course.id, [item["course_id"] for item in courses.data["courses"]])

    def test_full_flow_from_class_link_to_student_result(self):
        self.assertEqual(self.http.get("/api/v1/health/").status_code, 200)
        allowed = self.http.get("/api/v1/allowed-files/", **self.platform_headers)
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.data[0]["extension"], "py")

        self.assertEqual(
            self.http.get("/api/v1/runcodes/classes/", **self.platform_headers).status_code,
            403,
        )
        classes = self.http.get("/api/v1/runcodes/classes/", **self.teacher_headers)
        self.assertEqual(classes.status_code, 200)
        self.assertEqual(classes.data["classes"][0]["runcodes_class_id"], self.offering.id)
        self.assertFalse(classes.data["classes"][0]["linked"])
        self.assertEqual(classes.data["classes"][0]["university_id"], Course.objects.get(id=self.offering.course_id).university_id)

        linked = self.http.post(
            "/api/v1/runcodes/classes/link/",
            {"runcodes_class_id": self.offering.id},
            format="json",
            **self.teacher_headers,
        )
        self.assertEqual(linked.status_code, 201, linked.data)
        class_id = linked.data["class"]["external_id"]
        self.assertEqual(
            linked.data["runcodes_class"]["university_id"],
            Course.objects.get(id=self.offering.course_id).university_id,
        )
        self.assertEqual(class_id, f"runcodes-class-{self.offering.id}")
        self.assertEqual(Offering.objects.count(), 1)

        activity_payload = {
            "external_id": "platform:activity:sum-1",
            "class_id": class_id,
            "title": "Soma de dois números",
            "description": "Leia dois inteiros e imprima a soma.",
            "allowed_files": ["py"],
            "exercise_type": "compilable",
            "starts_at": (timezone.now() - timedelta(hours=1)).isoformat(),
            "ends_at": (timezone.now() + timedelta(days=30)).isoformat(),
        }
        self.assertEqual(
            self.http.post("/api/v1/activities/", activity_payload, format="json", **self.platform_headers).status_code,
            403,
        )
        activity = self.http.post(
            "/api/v1/activities/", activity_payload, format="json", **self.teacher_headers
        )
        self.assertEqual(activity.status_code, 201, activity.data)
        self.assertEqual(activity.data["class_id"], class_id)
        self.assertEqual(activity.data["allowed_files"], ["py"])
        self.assertEqual(Exercise.objects.get().offering_id, self.offering.id)
        self.assertEqual(ApiActivity.objects.count(), 1)

        with patch("core.serializers.StorageService") as storage:
            storage.return_value.save_commit_file.return_value = (
                "1/test-upload.py", "test-hash", "py"
            )
            test_case = self.http.post(
                "/api/v1/activities/platform:activity:sum-1/test-cases/",
                {
                    "external_id": "platform:case:sum-1:1",
                    "input": "2 3\n",
                    "expected_output": "5\n",
                    "timeout_seconds": 5,
                    "show_user_output": True,
                },
                format="json",
                **self.platform_headers,
            )
            self.assertEqual(test_case.status_code, 201, test_case.data)
            storage.return_value.save_case_io.assert_called_once()

            submission = self.http.post(
                "/api/v1/submissions/",
                {
                    "external_id": "platform:submission:1001",
                    "activity_id": "platform:activity:sum-1",
                    "participant_id": "platform:student:1234",
                    "participant_name": "Ana Beatriz Lima",
                    "file": SimpleUploadedFile("solution.py", b"a,b=map(int,input().split())\nprint(a+b)\n"),
                },
                format="multipart",
                **self.platform_headers,
            )
            self.assertEqual(submission.status_code, 201, submission.data)
            self.assertEqual(submission.data["result"]["status"], Commit.STATUS_IN_QUEUE)

            second_submission = self.http.post(
                "/api/v1/submissions/",
                {
                    "external_id": "platform:submission:1002",
                    "activity_id": "platform:activity:sum-1",
                    "participant_id": "platform:student:1234",
                    "file": SimpleUploadedFile("solution.py", b"a,b=map(int,input().split())\nprint(a+b)\n"),
                },
                format="multipart",
                **self.platform_headers,
            )
            self.assertEqual(second_submission.status_code, 201, second_submission.data)
            self.assertEqual(storage.return_value.save_commit_file.call_count, 2)

        participant = ApiParticipant.objects.get(external_id="platform:student:1234")
        self.assertEqual(participant.display_name, "Ana Beatriz Lima")
        self.assertEqual(ApiEnrollment.objects.filter(participant=participant).count(), 1)
        self.assertTrue(
            Enrollment.objects.filter(
                offering_id=self.offering.id,
                user_email=participant.legacy_user_email,
                role=Enrollment.ROLE_STUDENT,
            ).exists()
        )

        # The engine is asynchronous. Simulate its database result and verify
        # what the platform receives through the public API.
        commit = Commit.objects.get(id=ApiSubmission.objects.get(external_id="platform:submission:1001").legacy_commit_id)
        commit.status = Commit.STATUS_COMPLETED
        commit.corrects = 1
        commit.score = Decimal("10.00")
        commit.compiled = True
        commit.save(update_fields=["status", "corrects", "score", "compiled"])
        CommitExerciseCase.objects.create(
            commit_id=commit.id,
            exercise_case_id=ExerciseCase.objects.get().id,
            cputime=Decimal("0.0040"),
            memused=1024,
            output="5\n",
            output_type=1,
            status=0,
            status_message="",
            error="",
        )
        case_id = ExerciseCase.objects.get().id
        with patch(
            "core.serializers.StorageService.get_commit_outputs",
            return_value={case_id: "5\n"},
        ) as get_outputs:
            result = self.http.get(
                "/api/v1/submissions/platform:submission:1001/", **self.platform_headers
            )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["result"]["score"], Decimal("10.00"))
        self.assertEqual(result.json()["result"]["score"], 10.0)
        self.assertEqual(result.data["result"]["cases"][0]["test_case_id"], "platform:case:sum-1:1")
        self.assertTrue(result.data["result"]["cases"][0]["show_user_output"])
        self.assertEqual(result.data["result"]["cases"][0]["user_output"], "5\n")
        self.assertTrue(result.data["result"]["cases"][0]["user_output_available"])
        get_outputs.assert_called_once_with(commit.id, [case_id])

        with patch(
            "core.serializers.StorageService.get_commit_outputs",
            return_value={case_id: "5\n"},
        ):
            history = self.http.get(
                "/api/v1/activities/platform:activity:sum-1/submissions/",
                {"participant_id": "platform:student:1234"},
                **self.platform_headers,
            )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data["count"], 2)
        self.assertEqual(history.data["submissions"][0]["external_id"], "platform:submission:1002")
        self.assertEqual(history.data["submissions"][1]["external_id"], "platform:submission:1001")
        self.assertTrue(
            history.data["submissions"][1]["result"]["cases"][0]["show_user_output"]
        )
        self.assertEqual(
            history.data["submissions"][1]["result"]["cases"][0]["user_output"],
            "5\n",
        )
        self.assertTrue(
            history.data["submissions"][1]["result"]["cases"][0]["user_output_available"]
        )

    def test_submission_file_returns_original_code_only_to_owning_platform(self):
        self.prepare_activity()
        source = b"print('ola, mundo')\n"
        with patch("core.serializers.StorageService") as upload_storage:
            upload_storage.return_value.save_commit_file.return_value = (
                "1/submission-source.py", "test-hash", "py"
            )
            submitted = self.submit(content=source)
        self.assertEqual(submitted.status_code, 201, submitted.data)

        with patch("core.views.StorageService") as download_storage:
            download_storage.return_value.open_commit_file.return_value = {
                "Body": BytesIO(source),
                "ContentLength": len(source),
            }
            url = "/api/v1/submissions/submission-1/file/"
            response = self.http.get(url, **self.platform_headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")
            self.assertIn("inline", response["Content-Disposition"])
            self.assertEqual(response["Content-Length"], str(len(source)))
            self.assertEqual(b"".join(response.streaming_content), source)
            download_storage.return_value.open_commit_file.assert_called_once_with(
                "1/submission-source.py"
            )

            self.assertEqual(self.http.get(url).status_code, 403)
            other_token = "other-platform-token"
            ApiClient.objects.create(
                name="Other platform",
                api_key_hash=hash_api_key(other_token),
                active=True,
            )
            self.assertEqual(
                self.http.get(url, HTTP_X_API_KEY=other_token).status_code, 404
            )
            download_storage.return_value.open_commit_file.assert_called_once()

            download_storage.return_value.open_commit_file.return_value = {
                "Body": BytesIO(source),
                "ContentLength": len(source),
            }
            preview_url = "/api/v1/submissions/submission-1/source/"
            preview = self.http.get(preview_url, **self.platform_headers)
            self.assertEqual(preview.status_code, 200, preview.data)
            self.assertEqual(
                preview.data,
                {
                    "external_id": "submission-1",
                    "filename": "solution.py",
                    "files": [{"path": "solution.py", "content": source.decode("utf-8")}],
                    "omitted_files": [],
                },
            )
            self.assertEqual(self.http.get(preview_url).status_code, 403)
            self.assertEqual(
                self.http.get(preview_url, HTTP_X_API_KEY=other_token).status_code, 404
            )
            self.assertEqual(download_storage.return_value.open_commit_file.call_count, 2)

    def test_zip_source_preview_lists_code_and_bounds_expansion(self):
        self.prepare_activity()
        zip_file_type = AllowedFile.objects.create(
            name="Makefile", extension="zip", compilable=True, available=True
        )
        AllowedFilesExercise.objects.create(
            exercise_id=Exercise.objects.get().id, allowed_file_id=zip_file_type.id
        )
        archive_buffer = BytesIO()
        with ZipFile(archive_buffer, "w", ZIP_DEFLATED) as archive:
            archive.writestr("Makefile", "all:\n\tgcc src/main.c -o main\n")
            archive.writestr("src/main.c", "int main(void) { return 0; }\n")
            archive.writestr("assets/image.png", b"\x89PNG\x00binary")
        archive_bytes = archive_buffer.getvalue()

        with patch("core.serializers.StorageService") as upload_storage:
            upload_storage.return_value.save_commit_file.return_value = (
                "1/source.zip", "test-hash", "zip"
            )
            submitted = self.http.post(
                "/api/v1/submissions/",
                {
                    "external_id": "zip-submission",
                    "activity_id": "activity-1",
                    "participant_id": "student-1",
                    "participant_name": "Ana Beatriz Lima",
                    "file": SimpleUploadedFile("source.zip", archive_bytes),
                },
                format="multipart",
                **self.platform_headers,
            )
        self.assertEqual(submitted.status_code, 201, submitted.data)

        with patch("core.views.StorageService") as download_storage:
            download_storage.return_value.open_commit_file.return_value = {
                "Body": BytesIO(archive_bytes),
                "ContentLength": len(archive_bytes),
            }
            response = self.http.get(
                "/api/v1/submissions/zip-submission/source/", **self.platform_headers
            )
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["filename"], "source.zip")
            self.assertEqual(
                response.data["files"],
                [
                    {"path": "Makefile", "content": "all:\n\tgcc src/main.c -o main\n"},
                    {"path": "src/main.c", "content": "int main(void) { return 0; }\n"},
                ],
            )
            self.assertEqual(response.data["omitted_files"], ["assets/image.png"])

        oversized_buffer = BytesIO()
        with ZipFile(oversized_buffer, "w", ZIP_DEFLATED) as archive:
            archive.writestr("src/large.c", b"x" * 2_100_000)
        oversized_bytes = oversized_buffer.getvalue()
        with patch("core.serializers.StorageService") as upload_storage:
            upload_storage.return_value.save_commit_file.return_value = (
                "1/large.zip", "second-hash", "zip"
            )
            submitted = self.http.post(
                "/api/v1/submissions/",
                {
                    "external_id": "large-zip-submission",
                    "activity_id": "activity-1",
                    "participant_id": "student-1",
                    "file": SimpleUploadedFile("large.zip", oversized_bytes),
                },
                format="multipart",
                **self.platform_headers,
            )
        self.assertEqual(submitted.status_code, 201, submitted.data)
        with patch("core.views.StorageService") as download_storage:
            download_storage.return_value.open_commit_file.return_value = {
                "Body": BytesIO(oversized_bytes),
                "ContentLength": len(oversized_bytes),
            }
            response = self.http.get(
                "/api/v1/submissions/large-zip-submission/source/",
                **self.platform_headers,
            )
            self.assertEqual(response.status_code, 413, response.data)

    def test_submission_file_without_stored_key_returns_not_found(self):
        self.prepare_activity()
        with patch("core.serializers.StorageService") as upload_storage:
            upload_storage.return_value.save_commit_file.return_value = (
                "1/submission-source.py", "test-hash", "py"
            )
            submitted = self.submit()
        self.assertEqual(submitted.status_code, 201, submitted.data)
        submission = ApiSubmission.objects.get(external_id="submission-1")
        Commit.objects.filter(id=submission.legacy_commit_id).update(aws_key=None)

        with patch("core.views.StorageService") as download_storage:
            response = self.http.get(
                "/api/v1/submissions/submission-1/file/", **self.platform_headers
            )
        self.assertEqual(response.status_code, 404)
        download_storage.assert_not_called()

    def test_banned_enrollment_is_never_reactivated(self):
        self.prepare_activity()
        with patch("core.serializers.StorageService") as storage:
            storage.return_value.save_commit_file.return_value = ("key", "hash", "py")
            first = self.submit()
            self.assertEqual(first.status_code, 201, first.data)
            participant = ApiParticipant.objects.get(external_id="student-1")
            legacy_enrollment = Enrollment.objects.get(user_email=participant.legacy_user_email)
            legacy_enrollment.banned = True
            legacy_enrollment.save(update_fields=["banned"])

            blocked = self.submit(external_id="submission-2", participant_name=None)
            self.assertEqual(blocked.status_code, 400, blocked.data)
            self.assertEqual(blocked.data["participant_id"], ["Participant enrollment is banned."])

            ApiEnrollment.objects.filter(participant=participant).delete()
            still_blocked = self.submit(external_id="submission-3", participant_name=None)
            self.assertEqual(still_blocked.status_code, 400, still_blocked.data)
            self.assertTrue(Enrollment.objects.get(id=legacy_enrollment.id).banned)
            self.assertEqual(ApiSubmission.objects.count(), 1)

    def test_submission_window_and_test_cases_are_required(self):
        now = timezone.now()
        self.prepare_activity(starts_at=now + timedelta(hours=1), with_case=False)
        with patch("core.serializers.StorageService"):
            before_opening = self.submit()
            self.assertEqual(before_opening.status_code, 400, before_opening.data)
            self.assertEqual(before_opening.data["activity_id"], ["Activity is not open for submissions."])

            exercise = Exercise.objects.get()
            exercise.open_date = now - timedelta(hours=1)
            exercise.save(update_fields=["open_date"])
            without_cases = self.submit()
            self.assertEqual(without_cases.status_code, 400, without_cases.data)
            self.assertEqual(without_cases.data["activity_id"], ["Activity has no test cases."])

            ExerciseCase.objects.create(
                exercise_id=exercise.id, input="", input_type=1, output="5\n", output_type=1,
                maxmemsize=4096, cputime=5, stacksize=2048, file_size=10000,
                last_update=timezone.now(),
            )
            exercise.deadline = now - timedelta(minutes=1)
            exercise.save(update_fields=["deadline"])
            after_deadline = self.submit()
            self.assertEqual(after_deadline.status_code, 400, after_deadline.data)
            self.assertEqual(after_deadline.data["activity_id"], ["Activity submission deadline has passed."])
            self.assertEqual(ApiParticipant.objects.count(), 1)  # The linked teacher only.

    def test_activity_date_offsets_are_preserved_as_local_wall_time(self):
        payload = self.prepare_activity(with_case=False)
        payload["external_id"] = "activity-with-offset"
        payload["starts_at"] = "2026-10-01T08:00:00-03:00"
        payload["ends_at"] = "2026-10-02T18:00:00-03:00"
        response = self.http.post(
            "/api/v1/activities/", payload, format="json", **self.teacher_headers
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["starts_at"], "2026-10-01T08:00:00-03:00")
        self.assertEqual(response.data["ends_at"], "2026-10-02T18:00:00-03:00")
        exercise = Exercise.objects.get(id=ApiActivity.objects.get(external_id="activity-with-offset").legacy_exercise_id)
        self.assertEqual(exercise.open_date.hour, 8)
        self.assertEqual(exercise.deadline.hour, 18)

    def test_retries_require_the_same_payload_and_remain_valid_after_deadline(self):
        payload = self.prepare_activity()
        repeated_activity = self.http.post(
            "/api/v1/activities/", payload, format="json", **self.teacher_headers
        )
        self.assertEqual(repeated_activity.status_code, 201, repeated_activity.data)
        changed_activity = self.http.post(
            "/api/v1/activities/", {**payload, "title": "Outra atividade"},
            format="json", **self.teacher_headers,
        )
        self.assertEqual(changed_activity.status_code, 409, changed_activity.data)
        self.assertEqual(ApiActivity.objects.count(), 1)

        case_payload = {"external_id": "case-1", "input": "2 3\n", "expected_output": "5\n"}
        with patch("core.serializers.StorageService") as storage:
            repeated_case = self.http.post(
                "/api/v1/activities/activity-1/test-cases/", case_payload,
                format="json", **self.platform_headers,
            )
            self.assertEqual(repeated_case.status_code, 201, repeated_case.data)
            changed_case = self.http.post(
                "/api/v1/activities/activity-1/test-cases/",
                {**case_payload, "expected_output": "6\n"},
                format="json", **self.platform_headers,
            )
            self.assertEqual(changed_case.status_code, 409, changed_case.data)
            storage.return_value.save_case_io.assert_not_called()

            storage.return_value.save_commit_file.return_value = ("key", "hash", "py")
            first = self.submit()
            self.assertEqual(first.status_code, 201, first.data)
            same = self.submit(participant_name=None)
            self.assertEqual(same.status_code, 201, same.data)
            changed = self.submit(content=b"print(6)\n", participant_name=None)
            self.assertEqual(changed.status_code, 409, changed.data)
            changed_name = self.submit(participant_name="Outra pessoa")
            self.assertEqual(changed_name.status_code, 409, changed_name.data)
            self.assertEqual(storage.return_value.save_commit_file.call_count, 1)

            exercise = Exercise.objects.get()
            exercise.deadline = timezone.now() - timedelta(minutes=1)
            exercise.save(update_fields=["deadline"])
            retry_after_deadline = self.submit(participant_name=None)
            self.assertEqual(retry_after_deadline.status_code, 201, retry_after_deadline.data)
            self.assertEqual(ApiSubmission.objects.count(), 1)

    def test_statement_and_compilation_attachments_use_legacy_records_and_storage(self):
        self.prepare_activity()
        activity = ApiActivity.objects.get(external_id="activity-1")
        url = "/api/v1/activities/activity-1/attachments/"

        with patch("core.serializers.StorageService") as upload_storage, patch(
            "core.views.StorageService"
        ) as download_storage:
            statement_payload = {
                "external_id": "statement-1",
                "kind": "statement",
                "file": SimpleUploadedFile("enunciado.pdf", b"%PDF-test", content_type="application/pdf"),
            }
            no_key = self.http.post(
                url,
                {
                    "external_id": "statement-1", "kind": "statement",
                    "file": SimpleUploadedFile("enunciado.pdf", b"%PDF-test"),
                },
                format="multipart",
            )
            self.assertEqual(no_key.status_code, 403)

            statement = self.http.post(url, statement_payload, format="multipart", **self.platform_headers)
            self.assertEqual(statement.status_code, 201, statement.data)
            self.assertEqual(statement.data["filename"], "enunciado.pdf")
            self.assertEqual(statement.data["size_bytes"], 9)
            self.assertTrue(ExerciseFile.objects.filter(
                exercise_id=activity.legacy_exercise_id, path="enunciado.pdf"
            ).exists())

            compilation_payload = {
                "external_id": "helper-1",
                "kind": "compilation",
                "file": SimpleUploadedFile("helper.h", b"int sum(int a, int b);\n"),
            }
            compilation = self.http.post(url, compilation_payload, format="multipart", **self.platform_headers)
            self.assertEqual(compilation.status_code, 201, compilation.data)
            self.assertTrue(CompilationFile.objects.filter(
                exercise_id=activity.legacy_exercise_id, path="helper.h"
            ).exists())
            self.assertEqual(upload_storage.return_value.save_activity_attachment.call_count, 2)
            uploaded = [call.args[:3] for call in upload_storage.return_value.save_activity_attachment.call_args_list]
            self.assertIn((activity.legacy_exercise_id, "statement", "enunciado.pdf"), uploaded)
            self.assertIn((activity.legacy_exercise_id, "compilation", "helper.h"), uploaded)

            listing = self.http.get(url, **self.platform_headers)
            self.assertEqual(listing.status_code, 200)
            self.assertEqual([item["kind"] for item in listing.data], ["statement", "compilation"])

            other_token = "other-platform-token"
            ApiClient.objects.create(
                name="Other platform", api_key_hash=hash_api_key(other_token), active=True
            )
            other_headers = {"HTTP_X_API_KEY": other_token}
            self.assertEqual(self.http.get(url, **other_headers).status_code, 404)
            self.assertEqual(
                self.http.get(
                    "/api/v1/activities/activity-1/attachments/statement-1/download/",
                    **other_headers,
                ).status_code,
                404,
            )

            repeat = self.http.post(
                url,
                {
                    "external_id": "statement-1", "kind": "statement",
                    "file": SimpleUploadedFile("enunciado.pdf", b"%PDF-test"),
                },
                format="multipart", **self.platform_headers,
            )
            self.assertEqual(repeat.status_code, 201, repeat.data)
            self.assertEqual(ApiActivityAttachment.objects.count(), 2)
            self.assertEqual(upload_storage.return_value.save_activity_attachment.call_count, 2)

            changed = self.http.post(
                url,
                {
                    "external_id": "statement-1", "kind": "statement",
                    "file": SimpleUploadedFile("enunciado.pdf", b"different"),
                },
                format="multipart", **self.platform_headers,
            )
            self.assertEqual(changed.status_code, 409, changed.data)

            duplicate_name = self.http.post(
                url,
                {
                    "external_id": "statement-2", "kind": "statement",
                    "file": SimpleUploadedFile("enunciado.pdf", b"different"),
                },
                format="multipart", **self.platform_headers,
            )
            self.assertEqual(duplicate_name.status_code, 400, duplicate_name.data)

            download_storage.return_value.open_activity_attachment.return_value = {
                "Body": BytesIO(b"%PDF-test"), "ContentLength": 9,
            }
            downloaded = self.http.get(
                "/api/v1/activities/activity-1/attachments/statement-1/download/",
                **self.platform_headers,
            )
            self.assertEqual(downloaded.status_code, 200)
            self.assertEqual(b"".join(downloaded.streaming_content), b"%PDF-test")
            download_storage.return_value.open_activity_attachment.assert_called_once_with(
                activity.legacy_exercise_id, "statement", "enunciado.pdf"
            )
