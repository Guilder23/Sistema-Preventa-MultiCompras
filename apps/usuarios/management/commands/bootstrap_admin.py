import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from apps.usuarios.models import PerfilUsuario


class Command(BaseCommand):
    help = "Creates the initial administrator from environment variables."

    def handle(self, *args, **options):
        username = os.environ.get("ADMIN_USERNAME", "admin").strip()
        email = os.environ.get("ADMIN_EMAIL", "admin@example.com").strip()
        password = os.environ.get("ADMIN_PASSWORD", "")

        if not username:
            raise CommandError("ADMIN_USERNAME cannot be empty.")
        if not password:
            raise CommandError("Set ADMIN_PASSWORD before starting the application.")

        user_model = get_user_model()
        with transaction.atomic():
            user = user_model.objects.select_for_update().filter(username=username).first()
            created = False
            if user is None:
                try:
                    with transaction.atomic():
                        user = user_model.objects.create_superuser(
                            username=username,
                            email=email,
                            password=password,
                        )
                    created = True
                except IntegrityError:
                    user = user_model.objects.select_for_update().filter(username=username).first()
                    if user is None:
                        raise

            changed = []
            if not user.is_active:
                user.is_active = True
                changed.append("is_active")
            if not user.is_staff:
                user.is_staff = True
                changed.append("is_staff")
            if not user.is_superuser:
                user.is_superuser = True
                changed.append("is_superuser")
            if changed:
                user.save(update_fields=changed)
            self.stdout.write(f"Administrator account '{username}' is ready.")

            perfil, _ = PerfilUsuario.objects.get_or_create(
                usuario=user,
                defaults={"rol": "administrador", "activo": True},
            )
            cambios_perfil = []
            if perfil.rol != "administrador":
                perfil.rol = "administrador"
                cambios_perfil.append("rol")
            if not perfil.activo:
                perfil.activo = True
                cambios_perfil.append("activo")
            if cambios_perfil:
                perfil.save(update_fields=cambios_perfil)

            if created:
                self.stdout.write(f"Created administrator account '{username}'.")
            else:
                self.stdout.write(f"Administrator account '{username}' is ready.")
