from django import forms
from django.utils import timezone

from .models import LegacyUser, Platform


class PlatformForm(forms.Form):
    name = forms.CharField(label="Nome da plataforma", max_length=255)
    expires_at = forms.DateTimeField(
        label="Expiração do token",
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        input_formats=["%Y-%m-%dT%H:%M"],
    )

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if Platform.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("Já existe uma plataforma com este nome.")
        return name

    def clean_expires_at(self):
        expires_at = self.cleaned_data["expires_at"]
        if expires_at <= timezone.now():
            raise forms.ValidationError("A expiração deve estar no futuro.")
        return expires_at


class PlatformTokenForm(forms.Form):
    expires_at = forms.DateTimeField(
        label="Nova expiração do token",
        widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        input_formats=["%Y-%m-%dT%H:%M"],
    )

    def clean_expires_at(self):
        expires_at = self.cleaned_data["expires_at"]
        if expires_at <= timezone.now():
            raise forms.ValidationError("A expiração deve estar no futuro.")
        return expires_at


class TeacherCredentialForm(forms.Form):
    teacher_email = forms.EmailField(label="E-mail do professor no Run.codes")
    label = forms.CharField(label="Identificação da credencial", max_length=255, required=False)

    def clean_teacher_email(self):
        email = self.cleaned_data["teacher_email"].strip().lower()
        teacher = LegacyUser.objects.filter(email=email).first()
        if not teacher:
            raise forms.ValidationError("Não existe uma conta com este e-mail no Run.codes.")
        if not teacher.confirmed:
            raise forms.ValidationError("A conta do professor ainda não confirmou o e-mail.")
        if teacher.type < 2:
            raise forms.ValidationError("Esta conta não possui perfil de professor no Run.codes.")
        return email
