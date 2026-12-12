from django.urls import path

from .views import registro_usuario

app_name = "tienda"
urlpatterns = [
    path("registro/", registro_usuario, name="registro"),
]
