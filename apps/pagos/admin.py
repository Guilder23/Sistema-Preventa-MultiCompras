from django.contrib import admin

from .models import PagoPedido, PagoPreventista


class PagoPedidoInline(admin.TabularInline):
    model = PagoPedido
    extra = 0
    can_delete = False
    readonly_fields = ("pedido", "venta_neta")


@admin.register(PagoPreventista)
class PagoPreventistaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "preventista",
        "fecha_desde",
        "fecha_hasta",
        "total_ventas",
        "porcentaje",
        "monto_pagado",
        "fecha_pago",
    )
    list_filter = ("fecha_pago",)
    search_fields = ("preventista__username", "preventista__first_name", "preventista__last_name")
    readonly_fields = (
        "preventista",
        "fecha_desde",
        "fecha_hasta",
        "total_ventas",
        "porcentaje",
        "monto_pagado",
        "fecha_pago",
        "comentario",
        "registrado_por",
        "fecha_registro",
    )
    inlines = (PagoPedidoInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False
