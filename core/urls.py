from django.urls import path

from .views import (
    ActivityCreateView,
    ActivityDetailView,
    HealthView,
    LanguageListView,
    ParticipantCreateView,
    ParticipantDetailView,
    StorageSetupView,
    SubmissionCreateView,
    SubmissionDetailView,
    TestCaseCreateView,
)


urlpatterns = [
    path("health/", HealthView.as_view(), name="v1-health"),
    path("system/storage/setup/", StorageSetupView.as_view(), name="v1-storage-setup"),
    path("languages/", LanguageListView.as_view(), name="v1-languages"),
    path("participants/", ParticipantCreateView.as_view(), name="v1-participant-create"),
    path("participants/<str:external_id>/", ParticipantDetailView.as_view(), name="v1-participant-detail"),
    path("activities/", ActivityCreateView.as_view(), name="v1-activity-create"),
    path("activities/<str:external_id>/", ActivityDetailView.as_view(), name="v1-activity-detail"),
    path(
        "activities/<str:activity_id>/test-cases/",
        TestCaseCreateView.as_view(),
        name="v1-test-case-create",
    ),
    path("submissions/", SubmissionCreateView.as_view(), name="v1-submission-create"),
    path("submissions/<str:external_id>/", SubmissionDetailView.as_view(), name="v1-submission-detail"),
]
