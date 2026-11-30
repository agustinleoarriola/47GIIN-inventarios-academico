"""Crea cuentas ficticias idempotentes para probar los perfiles de I1."""
import secrets

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Organization, OrganizationMembership


class Command(BaseCommand):
    help = "Crea una organización, tres cuentas y sus membresías ficticias de I1."

    def add_arguments(self, parser):
        parser.add_argument("--organization-code", default="i1-demo")

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        code = options["organization_code"]
        organization, _ = Organization.objects.get_or_create(
            code=code,
            defaults={"display_name": "Organización académica de demostración"},
        )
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
                raise CommandError(f"La cuenta ficticia {username} existe desactivada; no se reactivó automáticamente.")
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

