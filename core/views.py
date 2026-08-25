from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AllowedFile, ApiActivity, ApiParticipant, ApiSubmission
from .serializers import (
    ActivityCreateSerializer,
    ActivitySerializer,
    LanguageSerializer,
    ParticipantCreateSerializer,
    ParticipantSerializer,
    SubmissionCreateSerializer,
    SubmissionSerializer,
    TestCaseCreateSerializer,
    TestCaseSerializer,
)
from .services import StorageService
from .throttles import ClientRateThrottle, SubmissionCreateRateThrottle


class HealthView(APIView):
    allow_unauthenticated = True

    def get(self, request):
        return Response({"status": "ok", "service": "runcodes-evaluation-api", "version": "v1"})


class StorageSetupView(APIView):
    def post(self, request):
        StorageService().ensure_buckets()
        return Response({"status": "ok", "message": "Local storage buckets checked."})


class LanguageListView(generics.ListAPIView):
    serializer_class = LanguageSerializer

    def get_queryset(self):
        return AllowedFile.objects.filter(available=True, compilable=True).order_by("id")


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
        return ApiParticipant.objects.filter(client=self.request.api_client)


class ActivityCreateView(generics.CreateAPIView):
    serializer_class = ActivityCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = serializer.save()
        return Response(ActivitySerializer(activity).data, status=201)


class ActivityDetailView(generics.RetrieveAPIView):
    serializer_class = ActivitySerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiActivity.objects.select_related("creator").filter(client=self.request.api_client)


class TestCaseCreateView(generics.CreateAPIView):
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
    serializer_class = SubmissionCreateSerializer
    throttle_classes = [ClientRateThrottle, SubmissionCreateRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()
        return Response(SubmissionSerializer(submission).data, status=201)


class SubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = SubmissionSerializer
    lookup_field = "external_id"

    def get_queryset(self):
        return ApiSubmission.objects.select_related("activity", "participant").filter(client=self.request.api_client)
