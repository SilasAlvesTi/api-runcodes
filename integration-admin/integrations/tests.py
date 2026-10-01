from types import SimpleNamespace

from django.template.loader import render_to_string
from django.test import SimpleTestCase

from .forms import PlatformForm, PlatformTokenForm, TeacherCredentialForm


class DashboardWordingTests(SimpleTestCase):
    def test_form_labels_match_partner_university_and_platform_name(self):
        self.assertEqual(PlatformForm().fields["name"].label, "Nome da universidade parceira")
        self.assertEqual(TeacherCredentialForm().fields["label"].label, "Nome da plataforma")

    def test_pages_use_new_labels_without_changing_token_fields(self):
        home = render_to_string(
            "integrations/home.html",
            {"platforms": [], "form": PlatformForm()},
        )
        self.assertIn("Universidades parceiras cadastradas", home)
        self.assertIn("Nome da universidade parceira", home)
        self.assertIn("Gerar token de plataforma", home)

        platform = SimpleNamespace(
            id=1, name="Universidade de Teste", active=True, expires_at=None, is_expired=False
        )
        detail = render_to_string(
            "integrations/platform_detail.html",
            {
                "platform": platform,
                "credentials": [],
                "token_form": PlatformTokenForm(),
                "teacher_form": TeacherCredentialForm(),
            },
        )
        self.assertIn("UNIVERSIDADE PARCEIRA", detail)
        self.assertIn("Nome da plataforma", detail)
        self.assertNotIn("Identificação da credencial", detail)
