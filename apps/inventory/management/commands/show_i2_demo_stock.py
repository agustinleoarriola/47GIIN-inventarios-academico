"""Muestra los saldos derivados de la demostración académica I2 (solo lectura)."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.access.models import Organization
from apps.catalog.models import RawMaterial
from apps.inventory.services import stock_balance


class Command(BaseCommand):
    help = "Consulta los saldos de demostración de I2 sin modificar el inventario."

    DEMO_CODES = ("muestra-concentrado", "muestra-esencia")

    def handle(self, *args, **options):
        try:
            organization = Organization.objects.get(
                code=settings.I1_DEMO_ORGANIZATION_CODE,
                is_active=True,
            )
        except Organization.DoesNotExist as exc:
            raise CommandError("No existe la organización de demostración; ejecute seed_i1_demo.") from exc

        materials = list(RawMaterial.objects.filter(
            organization=organization,
            code__in=self.DEMO_CODES,
            is_active=True,
        ).select_related("base_unit").order_by("code"))
        if {material.code for material in materials} != set(self.DEMO_CODES):
            raise CommandError("Faltan materias primas; ejecute seed_i1_catalog.")

        for material in materials:
            try:
                balance = stock_balance(organization=organization, material=material)
            except ValidationError as exc:
                raise CommandError(
                    f"No se puede calcular un saldo consistente para {material.code}: {exc}"
                ) from exc
            self.stdout.write(
                f"{material.code} | {material.name} | {balance} {material.base_unit_id}"
            )

        self.stdout.write(self.style.SUCCESS("Consulta completada; no se modificaron movimientos ni saldos."))
