from django.contrib.auth import views as auth_views
from django.urls import path

from .views import registro_usuario

app_name = "tienda"
urlpatterns = [
    path("registro/", registro_usuario, name="registro"),
    path(
        "entrar/",
        auth_views.LoginView.as_view(template_name="tienda/login.html"),
        name="login",
    ),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
]
