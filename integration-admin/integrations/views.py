import secrets

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import PlatformForm, PlatformTokenForm, TeacherCredentialForm
from .models import LegacyUser, Platform, TeacherCredential


def hash_token(value):
    import hashlib

    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def new_token(prefix):
    return "{}_{}".format(prefix, secrets.token_urlsafe(32))


def reveal_token(request, token, title):
    request.session["issued_token"] = token
    request.session["issued_token_title"] = title


def dashboard_context(form=None):
    return {
        "platform_count": Platform.objects.count(),
        "active_platform_count": Platform.objects.filter(active=True).count(),
        "teacher_count": TeacherCredential.objects.filter(active=True).values("teacher_email").distinct().count(),
        "credential_count": TeacherCredential.objects.filter(active=True).count(),
        "platforms": Platform.objects.all(),
        "form": form or PlatformForm(),
    }


@login_required
def home(request):
    context = dashboard_context()
    context["issued_token"] = request.session.pop("issued_token", None)
    context["issued_token_title"] = request.session.pop("issued_token_title", None)
    return render(request, "integrations/home.html", context)


@login_required
def create_platform(request):
    if request.method != "POST":
        return redirect("home")
    form = PlatformForm(request.POST)
    if not form.is_valid():
        return render(request, "integrations/home.html", dashboard_context(form))
    token = new_token("rc_platform")
    platform = Platform.objects.create(
        name=form.cleaned_data["name"],
        api_key_hash=hash_token(token),
        active=True,
        expires_at=form.cleaned_data["expires_at"],
    )
    reveal_token(request, token, "Token de integração de {}".format(platform.name))
    messages.success(request, "Universidade parceira cadastrada. Copie a chave exibida a seguir; ela não será mostrada novamente.")
    return redirect("home")


@login_required
def platform_detail(request, platform_id):
    platform = get_object_or_404(Platform, id=platform_id)
    credentials = TeacherCredential.objects.filter(platform_id=platform.id)
    teachers = {teacher.email: teacher for teacher in LegacyUser.objects.filter(email__in=credentials.values("teacher_email"))}
    for credential in credentials:
        credential.teacher_display = teachers.get(credential.teacher_email)
    return render(
        request,
        "integrations/platform_detail.html",
        {
            "platform": platform,
            "credentials": credentials,
            "token_form": PlatformTokenForm(initial={"expires_at": platform.expires_at}),
            "teacher_form": TeacherCredentialForm(),
            "issued_token": request.session.pop("issued_token", None),
            "issued_token_title": request.session.pop("issued_token_title", None),
        },
    )


@login_required
def toggle_platform(request, platform_id):
    platform = get_object_or_404(Platform, id=platform_id)
    if request.method == "POST":
        platform.active = not platform.active
        platform.save(update_fields=["active"])
        messages.success(request, "Integração da universidade parceira {}.".format("ativada" if platform.active else "revogada"))
    return redirect("platform-detail", platform_id=platform.id)


@login_required
def rotate_platform_token(request, platform_id):
    platform = get_object_or_404(Platform, id=platform_id)
    if request.method != "POST":
        return redirect("platform-detail", platform_id=platform.id)
    form = PlatformTokenForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Informe uma data de expiração futura para gerar o novo token.")
        return redirect("platform-detail", platform_id=platform.id)
    token = new_token("rc_platform")
    platform.api_key_hash = hash_token(token)
    platform.expires_at = form.cleaned_data["expires_at"]
    platform.active = True
    platform.save(update_fields=["api_key_hash", "expires_at", "active"])
    reveal_token(request, token, "Novo token de integração de {}".format(platform.name))
    messages.success(request, "A chave anterior foi revogada e a nova chave foi emitida.")
    return redirect("platform-detail", platform_id=platform.id)


@login_required
def create_teacher_credential(request, platform_id):
    platform = get_object_or_404(Platform, id=platform_id)
    if request.method != "POST":
        return redirect("platform-detail", platform_id=platform.id)
    form = TeacherCredentialForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Não foi possível emitir a credencial. Verifique o professor informado.")
        return redirect("platform-detail", platform_id=platform.id)
    teacher = LegacyUser.objects.get(email=form.cleaned_data["teacher_email"])
    token = new_token("rc_teacher")
    with transaction.atomic():
        TeacherCredential.objects.filter(platform_id=platform.id, teacher_email=teacher.email, active=True).update(
            active=False, revoked_at=timezone.now()
        )
        TeacherCredential.objects.create(
            platform_id=platform.id,
            teacher_email=teacher.email,
            label=form.cleaned_data["label"].strip(),
            token_hash=hash_token(token),
        )
    reveal_token(request, token, "Credencial de {} para {}".format(teacher.name, platform.name))
    messages.success(request, "Credencial emitida. Uma credencial anterior deste professor nesta universidade parceira foi revogada.")
    return redirect("platform-detail", platform_id=platform.id)


@login_required
def revoke_teacher_credential(request, credential_id):
    credential = get_object_or_404(TeacherCredential, id=credential_id)
    if request.method == "POST" and credential.active:
        credential.active = False
        credential.revoked_at = timezone.now()
        credential.save(update_fields=["active", "revoked_at"])
        messages.success(request, "Credencial do professor revogada.")
    return redirect("platform-detail", platform_id=credential.platform_id)
