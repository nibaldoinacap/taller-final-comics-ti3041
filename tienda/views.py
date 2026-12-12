from urllib.parse import urlencode

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import RegistroUsuarioForm
from .models import Comic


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


def lista_comics(request):
    comics = Comic.objects.filter(activo=True).select_related("editorial")
    return render(request, "tienda/lista_comics.html", {"comics": comics})


def detalle_comic(request, comic_id):
    comic = get_object_or_404(
        Comic.objects.select_related("editorial"),
        pk=comic_id,
        activo=True,
    )
    return render(request, "tienda/detalle_comic.html", {"comic": comic})


def reservar_comic(request, comic_id):
    comic = get_object_or_404(Comic, pk=comic_id, activo=True)
    if not comic.disponible:
        return redirect("tienda:detalle_comic", comic_id=comic.pk)

    if not request.user.is_authenticated:
        detail_url = reverse("tienda:detalle_comic", args=[comic.pk])
        query = urlencode({"next": detail_url})
        return redirect(f"{reverse('tienda:login')}?{query}")

    return render(request, "tienda/reserva_pendiente.html", {"comic": comic})
