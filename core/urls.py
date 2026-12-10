from django.urls import path

from .views import (
    ActivityAttachmentDownloadView,
    ActivityAttachmentListCreateView,
    ActivityCreateView,
    ActivityDetailView,
    ActivitySubmissionListView,
    AllowedFileListView,
    HealthView,
    RunCodesClassLinkView,
    RunCodesClassListView,
    RunCodesCourseListView,
    SubmissionCreateView,
    SubmissionDetailView,
    SubmissionFileView,
    SubmissionSourceView,
    TestCaseCreateView,
)


urlpatterns = [
    path("health/", HealthView.as_view(), name="v1-health"),
    path("allowed-files/", AllowedFileListView.as_view(), name="v1-allowed-file-list"),
    path("runcodes/courses/", RunCodesCourseListView.as_view(), name="v1-runcodes-course-list"),
    path("runcodes/classes/", RunCodesClassListView.as_view(), name="v1-runcodes-class-list"),
    path("runcodes/classes/link/", RunCodesClassLinkView.as_view(), name="v1-runcodes-class-link"),
    path("activities/", ActivityCreateView.as_view(), name="v1-activity-create"),
    path("activities/<str:external_id>/", ActivityDetailView.as_view(), name="v1-activity-detail"),
    path(
        "activities/<str:activity_id>/attachments/",
        ActivityAttachmentListCreateView.as_view(),
        name="v1-activity-attachment-list-create",
    ),
    path(
        "activities/<str:activity_id>/attachments/<str:attachment_id>/download/",
        ActivityAttachmentDownloadView.as_view(),
        name="v1-activity-attachment-download",
    ),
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
    path("submissions/<str:external_id>/file/", SubmissionFileView.as_view(), name="v1-submission-file"),
    path("submissions/<str:external_id>/source/", SubmissionSourceView.as_view(), name="v1-submission-source"),
]
