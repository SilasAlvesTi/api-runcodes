from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .auth import HasApiKey
from .models import (
    AllowedFile,
    ApiActivity,
    ApiClass,
    ApiCourse,
    ApiParticipant,
    ApiSubmission,
    ApiUniversity,
    Course,
    Enrollment,
    Offering,
    University,
    User,
)
from .serializers import (
    ActivityCreateSerializer,
    ActivitySerializer,
    AllowedFileSerializer,
    ClassCreateSerializer,
    ClassSerializer,
    CourseCreateSerializer,
    CourseSerializer,
    EnrollmentCreateSerializer,
    EnrollmentSerializer,
    LanguageSerializer,
    ParticipantCreateSerializer,
    ParticipantSerializer,
    RunCodesClassLinkSerializer,
    RunCodesClassLookupSerializer,
    SubmissionCreateSerializer,
    SubmissionSerializer,
    TestCaseCreateSerializer,
    TestCaseSerializer,
    UniversityCreateSerializer,
    UniversitySerializer,
)
from .services import StorageService
from .throttles import ClientRateThrottle, SubmissionCreateRateThrottle


def teacher_class_ids(request):
    return ApiEnrollment.objects.filter(
        client=request.api_client,
        role=ApiEnrollment.ROLE_TEACHER,
        participant__legacy_user_email__iexact=request.runcodes_teacher.email,
    ).values("classroom_id")


def require_teacher_class_access(request, classroom):
    if not teacher_class_ids(request).filter(classroom_id=classroom.id).exists():
        raise PermissionDenied("The teacher token is not authorized for this class.")


class HealthView(APIView):
    allow_unauthenticated = True

    def get(self, request):
        return Response({"status": "ok", "service": "runcodes-evaluation-api", "version": "v1"})


class StorageSetupView(APIView):
    platform_token_only = True
    permission_classes = [HasApiKey]
    def post(self, request):
        StorageService().ensure_buckets()
        return Response({"status": "ok", "message": "Local storage buckets checked."})


class LanguageListView(generics.ListAPIView):
    serializer_class = LanguageSerializer

    def get_queryset(self):
        return AllowedFile.objects.filter(available=True, compilable=True).order_by("id")


class AllowedFileListView(generics.ListAPIView):
    """Lists every file type shown by the legacy exercise creation form."""

    serializer_class = AllowedFileSerializer

    def get_queryset(self):
        return AllowedFile.objects.filter(available=True).order_by("compilable", "id")


class UniversityCreateView(generics.CreateAPIView):
    serializer_class = UniversityCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        university = serializer.save()
        return Response(UniversitySerializer(university).data, status=201)


class UniversityDetailView(generics.RetrieveAPIView):
    serializer_class = UniversitySerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiUniversity.objects.filter(client=self.request.api_client)


class CourseCreateView(generics.CreateAPIView):
    serializer_class = CourseCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = serializer.save()
        return Response(CourseSerializer(course).data, status=201)


class CourseDetailView(generics.RetrieveAPIView):
    serializer_class = CourseSerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiCourse.objects.select_related("university").filter(client=self.request.api_client)


class ClassCreateView(generics.CreateAPIView):
    serializer_class = ClassCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        classroom = serializer.save()
        return Response(ClassSerializer(classroom).data, status=201)


class ClassDetailView(generics.RetrieveAPIView):
    serializer_class = ClassSerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiClass.objects.select_related("course").filter(client=self.request.api_client)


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
                    "university_abbreviation": university.abbreviation,
                    "university_name": university.name,
                    "linked": mapping is not None,
                    "class_id": mapping.external_id if mapping is not None else None,
                }
            )
        return Response({"classes": classes})


class RunCodesClassLinkView(APIView):
    """Creates API mappings for a real class without duplicating legacy records."""

    def post(self, request):
        serializer = RunCodesClassLinkSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        linked = serializer.save()
        return Response(
            {
                "class": ClassSerializer(linked["classroom"]).data,
                "teacher": ParticipantSerializer(linked["teacher"]).data,
                "runcodes_class": linked["runcodes_class"],
            },
            status=201,
        )


class EnrollmentCreateView(generics.CreateAPIView):
    serializer_class = EnrollmentCreateSerializer

    def get_classroom(self):
        classroom = generics.get_object_or_404(
            ApiClass.objects.select_related("course__university"),
            client=self.request.api_client,
            external_id=self.kwargs["class_id"],
        )
        require_teacher_class_access(self.request, classroom)
        return classroom

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["classroom"] = self.get_classroom()
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        return Response(EnrollmentSerializer(enrollment).data, status=201)


class ParticipantCreateView(generics.CreateAPIView):
    serializer_class = ParticipantCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        participant = serializer.save()
        return Response(ParticipantSerializer(participant).data, status=201)


class ParticipantDetailView(generics.RetrieveAPIView):
    serializer_class = ParticipantSerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiParticipant.objects.select_related("university").filter(client=self.request.api_client)


class ActivityCreateView(generics.ListCreateAPIView):
    serializer_class = ActivityCreateSerializer

    def get_queryset(self):
        return ApiActivity.objects.select_related("creator", "classroom").filter(
            client=self.request.api_client, classroom_id__in=teacher_class_ids(self.request)
        )

    def list(self, request, *args, **kwargs):
        return Response(ActivitySerializer(self.get_queryset(), many=True).data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = serializer.save()
        return Response(ActivitySerializer(activity).data, status=201)


class ActivityDetailView(generics.RetrieveAPIView):
    serializer_class = ActivitySerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiActivity.objects.select_related("creator", "classroom").filter(
            client=self.request.api_client, classroom_id__in=teacher_class_ids(self.request)
        )


class TestCaseCreateView(generics.CreateAPIView):
    serializer_class = TestCaseCreateSerializer

    def get_activity(self):
        return generics.get_object_or_404(
            ApiActivity,
            client=self.request.api_client,
            classroom_id__in=teacher_class_ids(self.request),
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
    serializer_class = SubmissionCreateSerializer
    throttle_classes = [ClientRateThrottle, SubmissionCreateRateThrottle]
    # Be explicit because submissions may arrive as JSON source code or as the
    # same multipart upload used by the legacy portal.
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()
        return Response(SubmissionSerializer(submission).data, status=201)


class SubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = SubmissionSerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiSubmission.objects.select_related("activity", "participant").filter(
            client=self.request.api_client, activity__classroom_id__in=teacher_class_ids(self.request)
        )
