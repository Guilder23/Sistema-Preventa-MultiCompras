from django import forms

from .models import HorarioDia


class HorarioDiaForm(forms.ModelForm):
    class Meta:
        model = HorarioDia
        fields = ("habilitado", "hora_inicio", "hora_fin")
        widgets = {
            "hora_inicio": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "hora_fin": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "habilitado": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        habilitado = cleaned_data.get("habilitado")
        hora_inicio = cleaned_data.get("hora_inicio")
        hora_fin = cleaned_data.get("hora_fin")
        if habilitado and hora_inicio and hora_fin and hora_fin <= hora_inicio:
            self.add_error("hora_fin", "La hora de cierre debe ser posterior a la hora de apertura.")
        return cleaned_data
