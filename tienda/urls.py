from django.contrib.auth import views as auth_views
from django.urls import path

from .views import (
    comprobante,
    detalle_comic,
    lista_comics,
    mis_reservas,
    registro_usuario,
    reservar_comic,
)

app_name = "tienda"
urlpatterns = [
    path("", lista_comics, name="lista_comics"),
    path("registro/", registro_usuario, name="registro"),
    path(
        "entrar/",
        auth_views.LoginView.as_view(template_name="tienda/login.html"),
        name="login",
    ),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    path("comics/<int:comic_id>/", detalle_comic, name="detalle_comic"),
    path(
        "comics/<int:comic_id>/reservar/",
        reservar_comic,
        name="reservar_comic",
    ),
    path("mis-reservas/", mis_reservas, name="mis_reservas"),
    path("comprobantes/<uuid:codigo>/", comprobante, name="comprobante"),
]
