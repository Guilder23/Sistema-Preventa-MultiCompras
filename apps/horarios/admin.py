from django.contrib import admin

from .models import HorarioDia


@admin.register(HorarioDia)
class HorarioDiaAdmin(admin.ModelAdmin):
    list_display = ("dia", "habilitado", "hora_inicio", "hora_fin", "actualizado_en")
    list_editable = ("habilitado", "hora_inicio", "hora_fin")
