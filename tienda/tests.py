from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import RegistroUsuarioForm
from .models import Comic, Editorial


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


class AutenticacionUsuarioViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="comicfan",
            first_name="Alex",
            email="reader@example.com",
            password="Strong-comic-password-2026!",
        )

    def test_login_page_renders_for_anonymous_users(self):
        response = self.client.get(reverse("tienda:login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Entrar")
        self.assertContains(response, "Registrarse")
        self.assertNotContains(response, "Salir")

    def test_valid_login_starts_session_and_respects_next(self):
        response = self.client.post(
            reverse("tienda:login"),
            {
                "username": "comicfan",
                "password": "Strong-comic-password-2026!",
                "next": reverse("tienda:registro"),
            },
        )

        self.assertRedirects(response, reverse("tienda:registro"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_authenticated_menu_shows_name_and_post_logout_form(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("tienda:login"))

        self.assertContains(response, "Hola, Alex")
        self.assertContains(response, 'action="/salir/" method="post"')
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertNotContains(response, "Registrarse")

    def test_logout_ends_session_and_only_accepts_post(self):
        self.client.force_login(self.user)

        get_response = self.client.get(reverse("tienda:logout"))
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(reverse("tienda:logout"))

        self.assertEqual(post_response.status_code, 302)
        self.assertEqual(post_response["Location"], "/")
        self.assertNotIn("_auth_user_id", self.client.session)


class CatalogoComicViewTests(TestCase):
    def setUp(self):
        editorial = Editorial.objects.create(nombre="Editorial de prueba")
        self.comic = Comic.objects.create(
            editorial=editorial,
            titulo="Cómic disponible",
            descripcion="Una historia de prueba.",
            precio="5000.00",
            portada="comics/covers/disponible.jpg",
            stock=2,
        )
        self.agotado = Comic.objects.create(
            editorial=editorial,
            titulo="Cómic agotado",
            precio="3000.00",
            portada="comics/covers/agotado.jpg",
            stock=0,
        )
        self.inactivo = Comic.objects.create(
            editorial=editorial,
            titulo="Cómic inactivo",
            precio="2000.00",
            portada="comics/covers/inactivo.jpg",
            stock=5,
            activo=False,
        )

    def test_catalog_is_public_and_shows_active_comics(self):
        response = self.client.get(reverse("tienda:lista_comics"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.comic.titulo)
        self.assertContains(response, self.agotado.titulo)
        self.assertNotContains(response, self.inactivo.titulo)

    def test_comic_detail_is_public_and_marks_exhausted_comic(self):
        response = self.client.get(
            reverse("tienda:detalle_comic", args=[self.agotado.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.agotado.titulo)
        self.assertContains(response, "Agotado")

    def test_inactive_comic_detail_returns_404(self):
        response = self.client.get(
            reverse("tienda:detalle_comic", args=[self.inactivo.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_anonymous_reservation_redirects_to_login_with_comic_as_next(self):
        response = self.client.get(
            reverse("tienda:reservar_comic", args=[self.comic.pk])
        )

        self.assertEqual(response.status_code, 302)
        destination = urlsplit(response["Location"])
        self.assertEqual(destination.path, reverse("tienda:login"))
        self.assertEqual(
            parse_qs(destination.query)["next"],
            [reverse("tienda:detalle_comic", args=[self.comic.pk])],
        )

    def test_login_after_reservation_attempt_returns_to_comic_detail(self):
        user = get_user_model().objects.create_user(
            username="comicfan",
            password="Strong-comic-password-2026!",
        )
        reservation_response = self.client.get(
            reverse("tienda:reservar_comic", args=[self.comic.pk])
        )

        login_response = self.client.post(
            reservation_response["Location"],
            {
                "username": user.username,
                "password": "Strong-comic-password-2026!",
            },
        )

        self.assertRedirects(
            login_response,
            reverse("tienda:detalle_comic", args=[self.comic.pk]),
        )

    def test_authenticated_reservation_gate_shows_placeholder_without_a_form(self):
        user = get_user_model().objects.create_user(
            username="comicfan",
            password="Strong-comic-password-2026!",
        )
        self.client.force_login(user)

        response = self.client.get(
            reverse("tienda:reservar_comic", args=[self.comic.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "El formulario de reserva estará disponible")
        self.assertNotContains(response, "Confirmar reserva")
