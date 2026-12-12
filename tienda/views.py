from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import RegistroUsuarioForm


def registro_usuario(request):
    if request.method == "POST":
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "La cuenta se creó correctamente.")
            return redirect("tienda:registro")
    else:
        form = RegistroUsuarioForm()

    return render(request, "tienda/registro.html", {"form": form})
