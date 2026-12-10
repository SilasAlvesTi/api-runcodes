import mimetypes
from pathlib import Path

from botocore.exceptions import ClientError
from django.http import FileResponse
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .auth import HasApiKey, HasTeacherToken
from .models import (
    AllowedFile,
    ApiActivity,
    ApiActivityAttachment,
    ApiClass,
    ApiEnrollment,
    ApiSubmission,
    Commit,
    Course,
    Enrollment,
    Offering,
    University,
)
from .preview import preview_files, read_original
from .serializers import (
    ActivityCreateSerializer,
    ActivityAttachmentCreateSerializer,
    ActivityAttachmentSerializer,
    ActivitySerializer,
    AllowedFileSerializer,
    RunCodesClassCreateSerializer,
    RunCodesClassLinkSerializer,
    SubmissionCreateSerializer,
    SubmissionSerializer,
    TestCaseCreateSerializer,
    TestCaseSerializer,
)
from .throttles import ClientRateThrottle, SubmissionCreateRateThrottle
from .services import StorageService


def teacher_class_ids(request):
    return ApiEnrollment.objects.filter(
        client=request.api_client,
        role=ApiEnrollment.ROLE_TEACHER,
        participant__legacy_user_email__iexact=request.runcodes_teacher.email,
    ).values("classroom_id")


def get_submission_file(request, external_id):
    submission = generics.get_object_or_404(
        ApiSubmission, client=request.api_client, external_id=external_id
    )
    commit = generics.get_object_or_404(Commit, id=submission.legacy_commit_id)
    if not commit.aws_key:
        raise NotFound("Submission file not found.")

    try:
        stored = StorageService().open_commit_file(commit.aws_key)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in {"NoSuchKey", "404", "NotFound"}:
            raise NotFound("Submission file not found.") from exc
        raise
    return submission, stored


class HealthView(APIView):
    allow_unauthenticated = True

    def get(self, request):
        return Response({"status": "ok", "service": "runcodes-evaluation-api", "version": "v1"})


class AllowedFileListView(generics.ListAPIView):
    """Lists every file type shown by the legacy exercise creation form."""

    platform_token_only = True
    serializer_class = AllowedFileSerializer

    def get_queryset(self):
        return AllowedFile.objects.filter(available=True).order_by("compilable", "id")


class RunCodesCourseListView(APIView):
    """Lists courses registered by administrators for the teacher's university."""

    def get(self, request):
        courses = Course.objects.filter(
            university_id=request.runcodes_teacher.university_id
        ).exclude(code="RUN0001", title="Run Codes Test").order_by("title", "id")
        return Response(
            {"courses": [{"course_id": course.id, "code": course.code, "title": course.title} for course in courses]}
        )


class RunCodesClassListView(APIView):
    """Lists only classes owned by the professor represented by the teacher token."""

    def get(self, request):
        user = request.runcodes_teacher
        enrollments = Enrollment.objects.filter(
            user_email__iexact=user.email,
            role=Enrollment.ROLE_PROFESSOR,
            banned=False,
        ).order_by("offering_id")
        offerings = {
            offering.id: offering
            for offering in Offering.objects.filter(id__in=enrollments.values("offering_id"))
        }
        courses = {
            course.id: course
            for course in Course.objects.filter(id__in=[offering.course_id for offering in offerings.values()])
        }
        universities = {
            university.id: university
            for university in University.objects.filter(
                id__in=[course.university_id for course in courses.values()]
            )
        }
        mappings = {
            classroom.legacy_offering_id: classroom
            for classroom in ApiClass.objects.filter(
                client=request.api_client, legacy_offering_id__in=offerings.keys()
            )
        }
        classes = []
        for offering_id, offering in offerings.items():
            course = courses[offering.course_id]
            university = universities[course.university_id]
            mapping = mappings.get(offering_id)
            classes.append(
                {
                    "runcodes_class_id": offering.id,
                    "classroom": offering.classroom,
                    "end_date": offering.end_date,
                    "course_code": course.code,
                    "course_title": course.title,
                    "university_id": university.id,
                    "university_abbreviation": university.abbreviation,
                    "university_name": university.name,
                    "enrollment_code": offering.enrollment_code,
                    "linked": mapping is not None,
                    "class_id": mapping.external_id if mapping is not None else None,
                }
            )
        return Response({"classes": classes})

    def post(self, request):
        serializer = RunCodesClassCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        created = serializer.save()
        return Response(
            {
                "class": {"external_id": created["classroom"].external_id},
                "runcodes_class": {
                    **created["runcodes_class"],
                    "enrollment_code": created["enrollment_code"],
                },
            },
            status=201 if created["created"] else 200,
        )


class RunCodesClassLinkView(APIView):
    """Creates API mappings for a real class without duplicating legacy records."""

    def post(self, request):
        serializer = RunCodesClassLinkSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        linked = serializer.save()
        return Response(
            {
                "class": {"external_id": linked["classroom"].external_id},
                "runcodes_class": linked["runcodes_class"],
            },
            status=201,
        )


class ActivityCreateView(generics.ListCreateAPIView):
    serializer_class = ActivityCreateSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [HasApiKey()]
        return [HasApiKey(), HasTeacherToken()]

    def get_queryset(self):
        queryset = ApiActivity.objects.select_related("creator", "classroom").filter(
            client=self.request.api_client
        )
        if self.request.method == "GET":
            return queryset
        return queryset.filter(classroom_id__in=teacher_class_ids(self.request))

    def list(self, request, *args, **kwargs):
        return Response(ActivitySerializer(self.get_queryset(), many=True).data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = serializer.save()
        return Response(ActivitySerializer(activity).data, status=201)


class ActivityDetailView(generics.RetrieveAPIView):
    platform_token_only = True
    serializer_class = ActivitySerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiActivity.objects.select_related("creator", "classroom").filter(
            client=self.request.api_client
        )


class ActivityAttachmentListCreateView(APIView):
    platform_token_only = True
    parser_classes = [MultiPartParser]

    def get_activity(self, request, activity_id):
        return generics.get_object_or_404(
            ApiActivity, client=request.api_client, external_id=activity_id
        )

    def get(self, request, activity_id):
        activity = self.get_activity(request, activity_id)
        attachments = ApiActivityAttachment.objects.filter(activity=activity).order_by("created_at", "id")
        return Response(ActivityAttachmentSerializer(attachments, many=True).data)

    def post(self, request, activity_id):
        activity = self.get_activity(request, activity_id)
        serializer = ActivityAttachmentCreateSerializer(
            data=request.data, context={"request": request, "activity": activity}
        )
        serializer.is_valid(raise_exception=True)
        attachment = serializer.save()
        return Response(ActivityAttachmentSerializer(attachment).data, status=201)


class ActivityAttachmentDownloadView(APIView):
    platform_token_only = True

    def get(self, request, activity_id, attachment_id):
        attachment = generics.get_object_or_404(
            ApiActivityAttachment.objects.select_related("activity"),
            activity__client=request.api_client,
            activity__external_id=activity_id,
            external_id=attachment_id,
        )
        stored = StorageService().open_activity_attachment(
            attachment.activity.legacy_exercise_id, attachment.kind, attachment.filename
        )
        response = FileResponse(stored["Body"], as_attachment=True, filename=attachment.filename)
        if stored.get("ContentLength") is not None:
            response["Content-Length"] = str(stored["ContentLength"])
        return response


class ActivitySubmissionListView(APIView):
    """Lists a student's submissions for one activity owned by the platform."""

    platform_token_only = True

    def get(self, request, activity_id):
        participant_id = request.query_params.get("participant_id")
        if not participant_id:
            return Response(
                {"participant_id": ["This query parameter is required."]},
                status=400,
            )
        activity = generics.get_object_or_404(
            ApiActivity,
            client=request.api_client,
            external_id=activity_id,
        )
        submissions = ApiSubmission.objects.filter(
            client=request.api_client,
            activity=activity,
            participant__external_id=participant_id,
        ).order_by("-created_at")
        return Response(
            {
                "activity_id": activity.external_id,
                "participant_id": participant_id,
                "count": submissions.count(),
                "submissions": SubmissionSerializer(submissions, many=True).data,
            }
        )


class TestCaseCreateView(generics.CreateAPIView):
    platform_token_only = True
    serializer_class = TestCaseCreateSerializer

    def get_activity(self):
        return generics.get_object_or_404(
            ApiActivity,
            client=self.request.api_client,
            external_id=self.kwargs["activity_id"],
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["activity"] = self.get_activity()
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        test_case = serializer.save()
        return Response(TestCaseSerializer(test_case).data, status=201)


class SubmissionCreateView(generics.CreateAPIView):
    platform_token_only = True
    serializer_class = SubmissionCreateSerializer
    throttle_classes = [ClientRateThrottle, SubmissionCreateRateThrottle]
    parser_classes = [MultiPartParser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()
        return Response(SubmissionSerializer(submission).data, status=201)


class SubmissionDetailView(generics.RetrieveAPIView):
    platform_token_only = True
    serializer_class = SubmissionSerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiSubmission.objects.select_related("activity", "participant").filter(
            client=self.request.api_client
        )


class SubmissionFileView(APIView):
    """Returns the original file sent in a submission owned by this platform."""

    platform_token_only = True

    def get(self, request, external_id):
        submission, stored = get_submission_file(request, external_id)
        filename = Path(submission.filename).name
        guessed_type, _ = mimetypes.guess_type(filename)
        is_text = guessed_type is not None and (
            guessed_type.startswith("text/")
            or guessed_type in {"application/json", "application/javascript", "application/xml"}
        )
        response = FileResponse(
            stored["Body"],
            as_attachment=not is_text,
            filename=filename,
            content_type="text/plain; charset=utf-8" if is_text else "application/octet-stream",
        )
        if stored.get("ContentLength") is not None:
            response["Content-Length"] = str(stored["ContentLength"])
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class SubmissionSourceView(APIView):
    """Returns text files in a submission in a form ready for a code viewer."""

    platform_token_only = True

    def get(self, request, external_id):
        submission, stored = get_submission_file(request, external_id)
        files, omitted_files = preview_files(submission.filename, read_original(stored))
        response = Response(
            {
                "external_id": submission.external_id,
                "filename": submission.filename,
                "files": files,
                "omitted_files": omitted_files,
            }
        )
        response["Cache-Control"] = "private, no-store"
        return response
