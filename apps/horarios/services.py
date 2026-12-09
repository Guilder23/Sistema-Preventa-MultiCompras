from datetime import datetime

from django.utils import timezone

from .models import HorarioDia


ROLES_RESTRINGIDOS = {"preventista", "repartidor", "supervisor"}


def sistema_abierto(instante: datetime | None = None) -> bool:
    hora_local = timezone.localtime(instante) if instante else timezone.localtime()
    horario = HorarioDia.objects.filter(dia=hora_local.isoweekday()).first()
    if not horario or not horario.habilitado:
        return False
    return horario.hora_inicio <= hora_local.time().replace(tzinfo=None) < horario.hora_fin


def puede_ingresar(usuario, instante: datetime | None = None) -> bool:
    if not getattr(usuario, "is_authenticated", False):
        return True
    if usuario.is_superuser:
        return True

    perfil = getattr(usuario, "perfil", None)
    rol = getattr(perfil, "rol", None)
    if rol == "administrador" or rol not in ROLES_RESTRINGIDOS:
        return True
    return sistema_abierto(instante)
