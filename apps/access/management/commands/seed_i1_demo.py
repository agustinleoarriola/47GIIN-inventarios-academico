"""Prepara una organización y cuentas de demostración para los perfiles de I1."""
import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Organization, OrganizationMembership


class Command(BaseCommand):
    help = "Prepara una organización, tres cuentas y sus membresías de I1."

    def add_arguments(self, parser):
        parser.add_argument("--organization-code", default="i1-demo")

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        code = options["organization_code"]
        organization, created = Organization.objects.get_or_create(
            code=code,
            defaults={"display_name": "Barra Central"},
        )
        known_demo_names = {
            "Organización académica de demostración",
            "Organización ficticia",
            "Barra Central",
        }
        if not created and organization.display_name != "Barra Central":
            if organization.display_name not in known_demo_names:
                raise CommandError(
                    f"La organización {code} tiene un nombre personalizado; no se modificó."
                )
            organization.display_name = "Barra Central"
            organization.save(update_fields=["display_name"])
        created_credentials = []
        demo_users = (
            ("i1_bartender", OrganizationMembership.Profile.BARTENDER),
            ("i1_responsable", OrganizationMembership.Profile.RESPONSABLE),
            ("i1_administracion", OrganizationMembership.Profile.ADMINISTRACION),
        )
        for username, profile in demo_users:
            user, created = User.objects.get_or_create(username=username, defaults={"is_active": True})
            if created:
                password = secrets.token_urlsafe(24)
                user.set_password(password)
                user.save(update_fields=["password"])
                created_credentials.append((username, password))
            elif not user.is_active:
                raise CommandError(f"La cuenta de demostración {username} existe desactivada; no se reactivó automáticamente.")
            membership, membership_created = OrganizationMembership.objects.get_or_create(
                organization=organization, user=user, defaults={"profile": profile, "is_active": True}
            )
            if not membership_created and membership.profile != profile:
                raise CommandError(f"La membresía de {username} ya tiene otro perfil; no se sobrescribió.")

        if created_credentials:
            self.stdout.write(self.style.WARNING("Contraseñas temporales generadas; se muestran una vez y no se guardan en el repositorio."))
            for username, password in created_credentials:
                self.stdout.write(f"{username}: {password}")
        else:
            self.stdout.write("Las cuentas ya existían; no se cambió ninguna contraseña.")
        self.stdout.write(self.style.SUCCESS(f"Datos de demostración listos para {code}."))

