from datetime import timedelta
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import RegistroUsuarioForm, ReservaForm
from .models import Comic, Editorial, Reserva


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

    def test_authenticated_user_gets_reservation_form_with_account_details(self):
        user = get_user_model().objects.create_user(
            username="comicfan",
            first_name="Alex",
            email="alex@example.com",
            password="Strong-comic-password-2026!",
        )
        self.client.force_login(user)

        response = self.client.get(
            reverse("tienda:reservar_comic", args=[self.comic.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "alex@example.com")
        self.assertContains(response, 'name="rut"')
        self.assertContains(response, 'name="cantidad"')
        self.assertNotContains(response, 'name="email"')
        self.assertNotContains(response, 'name="first_name"')


class ReservaFormTests(TestCase):
    def test_only_asks_for_rut_and_quantity(self):
        form = ReservaForm()

        self.assertEqual(list(form.fields), ["rut", "cantidad"])

    def test_rejects_invalid_rut_and_quantity(self):
        form = ReservaForm(data={"rut": "11111111-2", "cantidad": 4})

        self.assertFalse(form.is_valid())
        self.assertIn("rut", form.errors)
        self.assertIn("cantidad", form.errors)


class ReservaFlowTests(TestCase):
    def setUp(self):
        editorial = Editorial.objects.create(nombre="Editorial de prueba")
        self.comic = Comic.objects.create(
            editorial=editorial,
            titulo="Cómic reservado",
            precio="5000.00",
            portada="comics/covers/reservado.jpg",
            stock=2,
        )
        self.user = get_user_model().objects.create_user(
            username="comicfan",
            first_name="Alex",
            email="alex@example.com",
            password="Strong-comic-password-2026!",
        )

    def test_reservation_uses_authenticated_account_and_decrements_stock(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("tienda:reservar_comic", args=[self.comic.pk]),
            {"rut": "11.111.111-1", "cantidad": 1},
        )

        reserva = Reserva.objects.get()
        self.assertRedirects(
            response,
            reverse("tienda:comprobante", args=[reserva.codigo]),
        )
        self.assertEqual(reserva.usuario, self.user)
        self.assertEqual(reserva.rut, "11111111-1")
        self.assertEqual(reserva.cantidad, 1)
        self.assertEqual(reserva.precio_unitario, Decimal("5000.00"))
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.stock, 1)

    def test_insufficient_stock_does_not_create_reservation_or_decrement(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("tienda:reservar_comic", args=[self.comic.pk]),
            {"rut": "11111111-1", "cantidad": 3},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No hay stock suficiente")
        self.assertFalse(Reserva.objects.exists())
        self.comic.refresh_from_db()
        self.assertEqual(self.comic.stock, 2)

    def test_my_reservations_are_owned_and_ordered_newest_first(self):
        other_user = get_user_model().objects.create_user(
            username="other",
            password="Another-strong-password-2026!",
        )
        older = Reserva.objects.create(
            usuario=self.user,
            comic=self.comic,
            rut="11111111-1",
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        newer = Reserva.objects.create(
            usuario=self.user,
            comic=self.comic,
            rut="11111111-1",
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        Reserva.objects.create(
            usuario=other_user,
            comic=self.comic,
            rut="11111111-1",
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        Reserva.objects.filter(pk=older.pk).update(
            creada_en=timezone.now() - timedelta(days=1)
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse("tienda:mis_reservas"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context["reservas"].values_list("pk", flat=True)),
            [newer.pk, older.pk],
        )

    def test_owner_can_view_receipt_with_account_details(self):
        reserva = Reserva.objects.create(
            usuario=self.user,
            comic=self.comic,
            rut="11111111-1",
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("tienda:comprobante", args=[reserva.codigo])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alex")
        self.assertContains(response, "alex@example.com")

    def test_other_account_gets_404_for_receipt(self):
        reserva = Reserva.objects.create(
            usuario=self.user,
            comic=self.comic,
            rut="11111111-1",
            cantidad=1,
            precio_unitario=self.comic.precio,
        )
        other_user = get_user_model().objects.create_user(
            username="other",
            password="Another-strong-password-2026!",
        )
        self.client.force_login(other_user)

        response = self.client.get(
            reverse("tienda:comprobante", args=[reserva.codigo])
        )

        self.assertEqual(response.status_code, 404)

    def test_anonymous_user_is_sent_to_login_for_my_reservations(self):
        response = self.client.get(reverse("tienda:mis_reservas"))

        self.assertRedirects(
            response,
            f"{reverse('tienda:login')}?next={reverse('tienda:mis_reservas')}",
            fetch_redirect_response=False,
        )
