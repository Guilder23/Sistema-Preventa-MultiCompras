from django.conf import settings
from django.db import models
from django.utils import timezone


class PagoPreventista(models.Model):
    preventista = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pagos_preventista",
    )
    fecha_desde = models.DateField()
    fecha_hasta = models.DateField()
    total_ventas = models.DecimalField(max_digits=14, decimal_places=2)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2)
    monto_pagado = models.DecimalField(max_digits=14, decimal_places=2)
    fecha_pago = models.DateField(default=timezone.localdate)
    comentario = models.TextField(blank=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pagos_preventista_registrados",
    )
    fecha_registro = models.DateTimeField(auto_now_add=True)
    pedidos = models.ManyToManyField(
        "pedidos.Pedido",
        through="PagoPedido",
        related_name="pagos_preventista",
    )

    class Meta:
        ordering = ["-fecha_pago", "-id"]
        verbose_name = "Pago a preventista"
        verbose_name_plural = "Pagos a preventistas"
        indexes = [
            models.Index(fields=["preventista", "fecha_desde", "fecha_hasta"]),
        ]

    def __str__(self):
        return f"Pago a {self.preventista} ({self.fecha_desde} - {self.fecha_hasta})"


class PagoPedido(models.Model):
    pago = models.ForeignKey(
        PagoPreventista,
        on_delete=models.CASCADE,
        related_name="pedidos_pagados",
    )
    pedido = models.OneToOneField(
        "pedidos.Pedido",
        on_delete=models.PROTECT,
        related_name="detalle_pago_preventista",
    )
    venta_neta = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name = "Preventa incluida en pago"
        verbose_name_plural = "Preventas incluidas en pagos"

    def __str__(self):
        return f"Pedido #{self.pedido_id} - pago #{self.pago_id}"
