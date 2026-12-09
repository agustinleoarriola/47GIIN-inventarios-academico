"""Carga idempotente de materias primas y presentaciones de demostración."""
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Organization
from apps.units.models import Unit

from apps.catalog.models import CommercialPresentation, RawMaterial


class Command(BaseCommand):
    help = "Carga dos materias primas para la consulta de I1."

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
            ("muestra-concentrado", "Concentrado de cítricos", "Concentrado ficticio de muestra", "presentacion-070", "Botella de 0,7 L", "Envase de muestra 0,7 L", Decimal("0.7")),
            ("muestra-esencia", "Esencia de vainilla", "Esencia ficticia de muestra", "presentacion-005", "Frasco de 0,05 L", "Envase de muestra 0,05 L", Decimal("0.05")),
        )
        for material_code, material_name, old_material_name, presentation_code, presentation_name, old_presentation_name, quantity in samples:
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
            if (
                material.base_unit_id != ml.pk
                or presentation.package_quantity != quantity
                or presentation.package_unit_id != liter.pk
            ):
                raise CommandError(
                    f"El registro {material_code}/{presentation_code} existe con datos distintos; no se sobrescribió."
                )
            if material.name not in {old_material_name, material_name}:
                raise CommandError(f"La materia prima {material_code} tiene un nombre personalizado; no se modificó.")
            if presentation.name not in {old_presentation_name, presentation_name}:
                raise CommandError(f"La presentación {presentation_code} tiene un nombre personalizado; no se modificó.")
            if material.name != material_name:
                material.name = material_name
                material.save(update_fields=["name"])
            if presentation.name != presentation_name:
                presentation.name = presentation_name
                presentation.save(update_fields=["name"])

        # Este producto se creó manualmente durante la demostración de I2. Si
        # sigue con su etiqueta técnica original, actualizar solo su nombre.
        # No se crea ni se altera ningún saldo, presentación o referencia.
        jarabe = RawMaterial.objects.filter(organization=organization, code="demo-jarabe").first()
        legacy_syrup_names = {"demo-jarabe", "Jarabe ficticio de prueba", "Jarabe de vainilla"}
        if jarabe and jarabe.name in legacy_syrup_names and jarabe.name != "Jarabe de vainilla":
            jarabe.name = "Jarabe de vainilla"
            jarabe.save(update_fields=["name"])

        self.stdout.write(self.style.SUCCESS("Catálogo de I1 listo (dos registros idempotentes)."))
