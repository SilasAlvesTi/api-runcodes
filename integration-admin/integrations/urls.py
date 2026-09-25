from django.urls import path

from . import views


urlpatterns = [
    path("", views.home, name="home"),
    path("platforms/create/", views.create_platform, name="create-platform"),
    path("platforms/<int:platform_id>/", views.platform_detail, name="platform-detail"),
    path("platforms/<int:platform_id>/toggle/", views.toggle_platform, name="toggle-platform"),
    path("platforms/<int:platform_id>/token/", views.rotate_platform_token, name="rotate-platform-token"),
    path("platforms/<int:platform_id>/teacher-credentials/", views.create_teacher_credential, name="create-teacher-credential"),
    path("teacher-credentials/<int:credential_id>/revoke/", views.revoke_teacher_credential, name="revoke-teacher-credential"),
]
