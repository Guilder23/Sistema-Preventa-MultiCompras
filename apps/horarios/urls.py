from django.urls import path

from . import views


urlpatterns = [
    path("horarios/", views.horario_sistema, name="horario_sistema"),
    path("horarios/<int:dia>/editar/", views.editar_horario_dia, name="editar_horario_dia"),
]
