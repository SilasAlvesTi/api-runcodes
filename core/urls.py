from django.urls import path

from .views import (
    ActivityCreateView,
    ActivityDetailView,
    ActivitySubmissionListView,
    AllowedFileListView,
    HealthView,
    RunCodesClassLinkView,
    RunCodesClassListView,
    SubmissionCreateView,
    SubmissionDetailView,
    TestCaseCreateView,
)


urlpatterns = [
    path("health/", HealthView.as_view(), name="v1-health"),
    path("allowed-files/", AllowedFileListView.as_view(), name="v1-allowed-file-list"),
    path("runcodes/classes/", RunCodesClassListView.as_view(), name="v1-runcodes-class-list"),
    path("runcodes/classes/link/", RunCodesClassLinkView.as_view(), name="v1-runcodes-class-link"),
    path("activities/", ActivityCreateView.as_view(), name="v1-activity-create"),
    path("activities/<str:external_id>/", ActivityDetailView.as_view(), name="v1-activity-detail"),
    path(
        "activities/<str:activity_id>/submissions/",
        ActivitySubmissionListView.as_view(),
        name="v1-activity-submission-list",
    ),
    path(
        "activities/<str:activity_id>/test-cases/",
        TestCaseCreateView.as_view(),
        name="v1-test-case-create",
    ),
    path("submissions/", SubmissionCreateView.as_view(), name="v1-submission-create"),
    path("submissions/<str:external_id>/", SubmissionDetailView.as_view(), name="v1-submission-detail"),
]
