import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .validators import validar_rut


class Editorial(models.Model):
    nombre = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "editorial"
        verbose_name_plural = "editoriales"

    def __str__(self):
        return self.nombre


class Comic(models.Model):
    editorial = models.ForeignKey(
        Editorial,
        on_delete=models.PROTECT,
        related_name="comics",
    )
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    portada = models.ImageField(upload_to="comics/covers/")
    stock = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["titulo"]
        verbose_name = "cómic"
        verbose_name_plural = "cómics"

    def __str__(self):
        return self.titulo

    @property
    def disponible(self):
        return self.activo and self.stock > 0


class Reserva(models.Model):
    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    comic = models.ForeignKey(
        Comic,
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    rut = models.CharField(max_length=10, validators=[validar_rut])
    cantidad = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(3)]
    )
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creada_en", "-pk"]
        verbose_name = "reserva"
        verbose_name_plural = "reservas"

    def __str__(self):
        return f"Reserva {self.codigo}"

    @property
    def total(self):
        return self.precio_unitario * self.cantidad
