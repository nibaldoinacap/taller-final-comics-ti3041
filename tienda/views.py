from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from .forms import RegistroUsuarioForm, ReservaForm
from .models import Comic, Reserva
from .services import crear_reserva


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


@require_http_methods(["GET", "POST"])
def reservar_comic(request, comic_id):
    comic = get_object_or_404(Comic, pk=comic_id, activo=True)
    if not comic.disponible:
        return redirect("tienda:detalle_comic", comic_id=comic.pk)

    if not request.user.is_authenticated:
        detail_url = reverse("tienda:detalle_comic", args=[comic.pk])
        query = urlencode({"next": detail_url})
        return redirect(f"{reverse('tienda:login')}?{query}")

    form = ReservaForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            reserva = crear_reserva(
                comic_id=comic.pk,
                usuario=request.user,
                rut=form.cleaned_data["rut"],
                cantidad=form.cleaned_data["cantidad"],
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            return redirect("tienda:comprobante", codigo=reserva.codigo)

    return render(
        request,
        "tienda/reservar.html",
        {"comic": comic, "form": form},
    )


@login_required
def mis_reservas(request):
    reservas = Reserva.objects.filter(usuario=request.user).select_related(
        "comic",
        "comic__editorial",
    )
    return render(request, "tienda/mis_reservas.html", {"reservas": reservas})


@login_required
def comprobante(request, codigo):
    reserva = get_object_or_404(
        Reserva.objects.select_related("comic", "comic__editorial", "usuario"),
        codigo=codigo,
        usuario=request.user,
    )
    return render(request, "tienda/comprobante.html", {"reserva": reserva})
