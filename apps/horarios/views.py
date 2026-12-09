from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.usuarios.decorators import role_required

from .forms import HorarioDiaForm
from .models import HorarioDia
from .services import sistema_abierto


def _contexto_horarios(form=None, dia_edicion=None):
    horarios = HorarioDia.objects.all()
    numero_dia_actual = timezone.localdate().isoweekday()
    return {
        "horarios": horarios,
        "form_horario": form or HorarioDiaForm(),
        "dia_edicion": dia_edicion,
        "horario_hoy": horarios.filter(dia=numero_dia_actual).first(),
        "sistema_abierto": sistema_abierto(),
    }


@role_required("administrador")
def horario_sistema(request):
    return render(request, "horarios/horarios.html", _contexto_horarios())


@role_required("administrador")
@require_http_methods(["POST"])
def editar_horario_dia(request, dia):
    horario = get_object_or_404(HorarioDia, dia=dia)
    form = HorarioDiaForm(request.POST, instance=horario)
    if form.is_valid():
        form.save()
        messages.success(request, f"Horario de {horario.get_dia_display()} actualizado.")
        return redirect("horario_sistema")

    context = _contexto_horarios(form=form, dia_edicion=horario)
    return render(request, "horarios/horarios.html", context, status=400)
