from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import HorarioDia
from .services import puede_ingresar, sistema_abierto


class HorarioSistemaTests(TestCase):
    def setUp(self):
        self.zona = ZoneInfo("America/La_Paz")
        self.admin = User.objects.create_user(username="admin-horarios", password="Password123")
        self.admin.perfil.rol = "administrador"
        self.admin.perfil.save(update_fields=["rol"])

    def test_horario_de_lunes_a_viernes_respeta_limite_de_cierre(self):
        apertura = datetime(2026, 12, 7, 9, 0, tzinfo=self.zona)
        cierre = datetime(2026, 12, 7, 16, 0, tzinfo=self.zona)

        self.assertTrue(sistema_abierto(apertura))
        self.assertFalse(sistema_abierto(cierre))

    def test_sabado_tiene_horario_corto_y_domingo_permanece_cerrado(self):
        sabado_dentro = datetime(2026, 12, 12, 12, 59, tzinfo=self.zona)
        sabado_cierre = datetime(2026, 12, 12, 13, 0, tzinfo=self.zona)
        domingo = datetime(2026, 12, 13, 10, 0, tzinfo=self.zona)

        self.assertTrue(sistema_abierto(sabado_dentro))
        self.assertFalse(sistema_abierto(sabado_cierre))
        self.assertFalse(sistema_abierto(domingo))

    def test_admin_conserva_acceso_y_roles_operativos_se_bloquean(self):
        instante_cerrado = datetime(2026, 12, 13, 10, 0, tzinfo=self.zona)
        preventista = User.objects.create_user(username="preventista-horario", password="Password123")
        supervisor = User.objects.create_user(username="supervisor-horario", password="Password123")
        repartidor = User.objects.create_user(username="repartidor-horario", password="Password123")
        supervisor.perfil.rol = "supervisor"
        supervisor.perfil.save(update_fields=["rol"])
        repartidor.perfil.rol = "repartidor"
        repartidor.perfil.save(update_fields=["rol"])

        self.assertTrue(puede_ingresar(self.admin, instante_cerrado))
        for usuario in (preventista, supervisor, repartidor):
            self.assertFalse(puede_ingresar(usuario, instante_cerrado))

    def test_admin_puede_editar_horario_desde_el_modulo(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("editar_horario_dia", args=[7]),
            {"habilitado": "on", "hora_inicio": "10:00", "hora_fin": "14:00"},
        )

        self.assertRedirects(response, reverse("horario_sistema"))
        domingo = HorarioDia.objects.get(dia=7)
        self.assertTrue(domingo.habilitado)
        self.assertEqual(domingo.hora_inicio.strftime("%H:%M"), "10:00")
        self.assertEqual(domingo.hora_fin.strftime("%H:%M"), "14:00")

    def test_pantalla_admin_muestra_los_siete_dias_y_los_archivos_asociados(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("horario_sistema"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["horarios"]), 7)
        self.assertContains(response, "09:00")
        self.assertContains(response, "13:00")
        self.assertContains(response, "css/horarios/horarios.css")
        self.assertContains(response, "js/horarios/horarios.js")

    def test_horario_invalido_no_se_guarda(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("editar_horario_dia", args=[1]),
            {"habilitado": "on", "hora_inicio": "16:00", "hora_fin": "09:00"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "La hora de cierre debe ser posterior", status_code=400)
        lunes = HorarioDia.objects.get(dia=1)
        self.assertEqual(lunes.hora_inicio.strftime("%H:%M"), "09:00")
        self.assertEqual(lunes.hora_fin.strftime("%H:%M"), "16:00")

    @patch("apps.horarios.middleware.puede_ingresar", return_value=False)
    def test_usuario_operativo_logueado_ve_pantalla_fuera_de_horario(self, _puede_ingresar):
        preventista = User.objects.create_user(username="bloqueado-horario", password="Password123")
        self.client.force_login(preventista)

        response = self.client.get(reverse("listar_pedidos"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "El sistema está fuera de horario", status_code=403)

    @patch("apps.usuarios.views.puede_ingresar", return_value=False)
    def test_login_operativo_se_rechaza_fuera_de_horario(self, _puede_ingresar):
        preventista = User.objects.create_user(username="login-horario", password="Password123")

        response = self.client.post(
            reverse("login"),
            {"username": "login-horario", "password": "Password123"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "El sistema está fuera de horario", status_code=403)
        self.assertNotIn("_auth_user_id", self.client.session)
