from datetime import time

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class HorarioDia(models.Model):
    DIAS = (
        (1, "Lunes"),
        (2, "Martes"),
        (3, "Miércoles"),
        (4, "Jueves"),
        (5, "Viernes"),
        (6, "Sábado"),
        (7, "Domingo"),
    )

    dia = models.PositiveSmallIntegerField(choices=DIAS, unique=True)
    habilitado = models.BooleanField(default=True)
    hora_inicio = models.TimeField(default=time(9, 0))
    hora_fin = models.TimeField(default=time(16, 0))
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["dia"]
        constraints = [
            models.CheckConstraint(
                condition=Q(hora_fin__gt=F("hora_inicio")) | Q(habilitado=False),
                name="horario_fin_despues_inicio",
            ),
        ]
        verbose_name = "Horario por día"
        verbose_name_plural = "Horarios por día"

    def clean(self):
        if self.habilitado and self.hora_fin <= self.hora_inicio:
            raise ValidationError({"hora_fin": "La hora de cierre debe ser posterior a la hora de apertura."})

    def __str__(self):
        nombre_dia = self.get_dia_display()
        if not self.habilitado:
            return f"{nombre_dia}: cerrado"
        return f"{nombre_dia}: {self.hora_inicio:%H:%M} - {self.hora_fin:%H:%M}"
