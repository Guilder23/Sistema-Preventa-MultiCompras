from urllib.parse import urlsplit

from django.conf import settings
from django.shortcuts import render
from django.urls import reverse

from .services import puede_ingresar


def _path_prefix(url: str) -> str:
    return urlsplit(url).path


class HorarioAccesoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = request.user
        if (
            usuario.is_authenticated
            and not usuario.is_superuser
            and not puede_ingresar(usuario)
            and request.path_info != reverse("logout")
            and not request.path_info.startswith(_path_prefix(settings.STATIC_URL))
        ):
            return render(request, "horarios/acceso_restringido.html", status=403)

        return self.get_response(request)
