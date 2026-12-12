from django.contrib import admin

from .models import Comic, Editorial


@admin.register(Editorial)
class EditorialAdmin(admin.ModelAdmin):
    search_fields = ["nombre"]


@admin.register(Comic)
class ComicAdmin(admin.ModelAdmin):
    list_display = ["titulo", "editorial", "precio", "stock", "disponible", "activo"]
    list_filter = ["editorial", "activo"]
    search_fields = ["titulo", "editorial__nombre"]

    @admin.display(boolean=True, description="Disponible")
    def disponible(self, comic):
        return comic.disponible
