from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .validators import normalizar_rut, validar_rut


class RegistroUsuarioForm(UserCreationForm):
    first_name = forms.CharField(label="Nombre", max_length=150, required=True)
    email = forms.EmailField(label="Correo electrónico", required=True)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        user_model = self._meta.model
        if user_model._default_manager.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Ya existe una cuenta con este correo electrónico."
            )
        return email


class ReservaForm(forms.Form):
    rut = forms.CharField(
        label="RUT",
        max_length=12,
        validators=[validar_rut],
        help_text="Ingresa tu RUT chileno.",
    )
    cantidad = forms.IntegerField(
        label="Cantidad",
        min_value=1,
        max_value=3,
    )

    def clean_rut(self):
        return normalizar_rut(self.cleaned_data["rut"])
