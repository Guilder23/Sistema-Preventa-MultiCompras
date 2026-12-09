from datetime import datetime
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.clientes.models import Cliente
from apps.pedidos.models import Pedido
from apps.usuarios.models import PerfilUsuario

from .models import PagoPedido, PagoPreventista


class PagosPreventistaTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin-pagos", password="Password123")
        self.admin.perfil.rol = "administrador"
        self.admin.perfil.save(update_fields=["rol"])

        self.preventista = User.objects.create_user(username="preventista-pagos", password="Password123")
        self.preventista.perfil.rol = "preventista"
        self.preventista.perfil.save(update_fields=["rol"])

        self.cliente = Cliente.objects.create(nombres="Tienda de prueba")
        self.fecha_venta = timezone.make_aware(datetime(2026, 12, 1, 12, 0))

    def crear_pedido(self, *, total, estado=Pedido.ESTADO_VENDIDO, preventista=None):
        return Pedido.objects.create(
            cliente=self.cliente,
            preventista=preventista or self.preventista,
            estado=estado,
            fecha_vendido=self.fecha_venta if estado == Pedido.ESTADO_VENDIDO else None,
            total=total,
        )

    def test_preview_incluye_solo_pedidos_entregados_del_preventista(self):
        vendido = self.crear_pedido(total="1000.00")
        self.crear_pedido(total="500.00", estado=Pedido.ESTADO_PENDIENTE)
        otro_preventista = User.objects.create_user(username="otro-preventista", password="Password123")
        PerfilUsuario.objects.filter(usuario=otro_preventista).update(rol="preventista")
        self.crear_pedido(total="700.00", preventista=otro_preventista)

        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("nuevo_pago"),
            {
                "preventista": self.preventista.pk,
                "fecha_desde": "2026-12-01",
                "fecha_hasta": "2026-12-31",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([pedido.pk for pedido in response.context["pedidos"]], [vendido.pk])
        self.assertEqual(response.context["total_ventas"], Decimal("1000.00"))

    def test_pago_calcula_comision_y_bloquea_el_mismo_periodo(self):
        pedido = self.crear_pedido(total="1000.00")
        self.client.force_login(self.admin)
        payload = {
            "preventista": self.preventista.pk,
            "fecha_desde": "2026-12-01",
            "fecha_hasta": "2026-12-31",
            "fecha_pago": "2026-12-31",
            "porcentaje": "5",
            "comentario": "Pago de diciembre",
        }

        response = self.client.post(reverse("nuevo_pago"), payload)

        self.assertRedirects(
            response,
            f"{reverse('admin_pagos')}?preventista={self.preventista.pk}&fecha_desde=2026-12-31&fecha_hasta=2026-12-31",
        )
        pago = PagoPreventista.objects.get()
        self.assertEqual(pago.total_ventas, Decimal("1000.00"))
        self.assertEqual(pago.monto_pagado, Decimal("50.00"))
        self.assertEqual(pago.comentario, "Pago de diciembre")
        self.assertEqual(PagoPedido.objects.get().pedido_id, pedido.pk)

        response = self.client.post(reverse("nuevo_pago"), payload, follow=True)

        self.assertEqual(PagoPreventista.objects.count(), 1)
        self.assertContains(response, "se cruza con otro ya pagado")

        payload["fecha_desde"] = "2026-11-30"
        payload["fecha_hasta"] = "2026-12-02"
        response = self.client.post(reverse("nuevo_pago"), payload, follow=True)

        self.assertEqual(PagoPreventista.objects.count(), 1)
        self.assertContains(response, "se cruza con otro ya pagado")

    def test_modulo_solo_es_accesible_para_administradores(self):
        preventista = User.objects.create_user(username="acceso-preventista", password="Password123")
        preventista.perfil.rol = "preventista"
        preventista.perfil.save(update_fields=["rol"])
        self.client.force_login(preventista)

        response = self.client.get(reverse("admin_pagos"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("dashboard"))

    def test_historial_filtra_por_preventista(self):
        PagoPreventista.objects.create(
            preventista=self.preventista,
            fecha_desde="2026-12-01",
            fecha_hasta="2026-12-31",
            total_ventas="1000.00",
            porcentaje="5.00",
            monto_pagado="50.00",
            fecha_pago="2026-12-31",
            registrado_por=self.admin,
        )

        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("admin_pagos"),
            {"preventista": self.preventista.pk, "fecha_desde": "2026-12-01", "fecha_hasta": "2026-12-31"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["cantidad_pagos"], 1)
        self.assertEqual(response.context["total_pagado"], Decimal("50.00"))

    def test_historial_y_registro_estan_en_paginas_separadas(self):
        self.crear_pedido(total="1000.00")
        self.client.force_login(self.admin)

        historial = self.client.get(reverse("admin_pagos"))
        nuevo_pago = self.client.get(
            reverse("nuevo_pago"),
            {
                "preventista": self.preventista.pk,
                "fecha_desde": "2026-12-01",
                "fecha_hasta": "2026-12-31",
            },
        )

        self.assertTemplateUsed(historial, "pagos/pagos.html")
        self.assertContains(historial, "Historial de pagos")
        self.assertNotContains(historial, "Porcentaje de comisión")
        self.assertTemplateUsed(nuevo_pago, "pagos/nuevo_pago.html")
        self.assertContains(nuevo_pago, "Porcentaje de comisión")
        self.assertContains(nuevo_pago, "css/pagos/nuevo_pago.css")
        self.assertContains(nuevo_pago, "js/pagos/nuevo_pago.js")
