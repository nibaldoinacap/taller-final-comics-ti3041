from django.db import models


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
