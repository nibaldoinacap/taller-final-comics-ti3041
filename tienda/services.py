from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from .models import Comic, Reserva
from .validators import normalizar_rut, validar_rut


@transaction.atomic
def crear_reserva(*, comic_id, usuario, rut, cantidad):
    if not 1 <= cantidad <= 3:
        raise ValidationError("La cantidad debe estar entre 1 y 3.")

    rut = normalizar_rut(rut)
    validar_rut(rut)

    try:
        comic = Comic.objects.get(pk=comic_id, activo=True)
    except Comic.DoesNotExist as exc:
        raise ValidationError("El cómic solicitado no está disponible.") from exc

    stock_actualizado = Comic.objects.filter(
        pk=comic.pk,
        activo=True,
        stock__gte=cantidad,
    ).update(stock=F("stock") - cantidad)
    if stock_actualizado != 1:
        raise ValidationError("No hay stock suficiente para esa cantidad.")

    return Reserva.objects.create(
        usuario=usuario,
        comic=comic,
        rut=rut,
        cantidad=cantidad,
        precio_unitario=comic.precio,
    )
