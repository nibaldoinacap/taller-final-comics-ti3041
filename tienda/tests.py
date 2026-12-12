from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import RegistroUsuarioForm


class RegistroUsuarioFormTests(TestCase):
    def test_requires_email(self):
        form = RegistroUsuarioForm(
            data={
                "username": "comicfan",
                "first_name": "Alex",
                "email": "",
                "password1": "Strong-comic-password-2026!",
                "password2": "Strong-comic-password-2026!",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_rejects_an_email_already_used_with_different_case(self):
        get_user_model().objects.create_user(
            username="existing",
            email="reader@example.com",
            password="Existing-password-2026!",
        )
        form = RegistroUsuarioForm(
            data={
                "username": "newreader",
                "first_name": "Alex",
                "email": "READER@example.com",
                "password1": "Strong-comic-password-2026!",
                "password2": "Strong-comic-password-2026!",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_rejects_password_that_fails_django_password_validators(self):
        form = RegistroUsuarioForm(
            data={
                "username": "comicfan",
                "first_name": "Alex",
                "email": "reader@example.com",
                "password1": "abc",
                "password2": "abc",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)


class RegistroUsuarioViewTests(TestCase):
    def test_creates_account_and_redirects_after_valid_post(self):
        response = self.client.post(
            reverse("tienda:registro"),
            {
                "username": "comicfan",
                "first_name": "Alex",
                "email": "reader@example.com",
                "password1": "Strong-comic-password-2026!",
                "password2": "Strong-comic-password-2026!",
            },
        )

        self.assertRedirects(response, reverse("tienda:registro"))
        user = get_user_model().objects.get(username="comicfan")
        self.assertEqual(user.first_name, "Alex")
        self.assertEqual(user.email, "reader@example.com")
        self.assertTrue(user.check_password("Strong-comic-password-2026!"))

    def test_registration_page_renders_form(self):
        response = self.client.get(reverse("tienda:registro"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Crear cuenta")
        self.assertContains(response, "Correo electrónico")
