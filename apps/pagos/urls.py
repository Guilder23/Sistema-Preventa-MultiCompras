from django.urls import path

from . import views


urlpatterns = [
    path("pagos/", views.admin_pagos, name="admin_pagos"),
    path("pagos/nuevo/", views.nuevo_pago, name="nuevo_pago"),
]
