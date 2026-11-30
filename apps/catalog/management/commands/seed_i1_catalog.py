"""Carga idempotente de productos y presentaciones estrictamente ficticios."""
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Organization
from apps.units.models import Unit

from apps.catalog.models import CommercialPresentation, RawMaterial


class Command(BaseCommand):
    help = "Carga dos materias primas ficticias para la consulta de I1."

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            organization = Organization.objects.get(
                code=settings.I1_DEMO_ORGANIZATION_CODE, is_active=True
            )
            ml = Unit.objects.get(code="ml", dimension=Unit.Dimension.VOLUME)
            liter = Unit.objects.get(code="L", dimension=Unit.Dimension.VOLUME)
        except (Organization.DoesNotExist, Unit.DoesNotExist) as exc:
            raise CommandError(
                "Ejecute primero migraciones y seed_i1_demo para crear la organización y las unidades."
            ) from exc

        samples = (
            ("muestra-concentrado", "Concentrado ficticio de muestra", "presentacion-070", "Envase de muestra 0,7 L", Decimal("0.7")),
            ("muestra-esencia", "Esencia ficticia de muestra", "presentacion-005", "Envase de muestra 0,05 L", Decimal("0.05")),
        )
        for material_code, material_name, presentation_code, presentation_name, quantity in samples:
            material, _ = RawMaterial.objects.get_or_create(
                organization=organization,
                code=material_code,
                defaults={"name": material_name, "base_unit": ml, "is_active": True},
            )
            presentation, _ = CommercialPresentation.objects.get_or_create(
                material=material,
                code=presentation_code,
                defaults={
                    "name": presentation_name,
                    "package_quantity": quantity,
                    "package_unit": liter,
                    "is_active": True,
                },
            )
            if material.base_unit_id != ml.pk or presentation.package_quantity != quantity or presentation.package_unit_id != liter.pk:
                raise CommandError(
                    f"El registro ficticio {material_code}/{presentation_code} existe con datos distintos; no se sobrescribió."
                )
        self.stdout.write(self.style.SUCCESS("Catálogo ficticio I1 listo (dos registros idempotentes)."))
