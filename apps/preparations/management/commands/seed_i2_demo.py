"""Carga una receta y su composición para la demostración de I2."""
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Organization
from apps.catalog.models import RawMaterial
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.models import Unit


class Command(BaseCommand):
    help = "Carga de forma idempotente la receta académica de demostración de I2."

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            organization = Organization.objects.get(
                code=settings.I1_DEMO_ORGANIZATION_CODE, is_active=True
            )
            unit = Unit.objects.get(code="ml", dimension=Unit.Dimension.VOLUME, is_base=True)
            materials = {
                material.code: material
                for material in RawMaterial.objects.filter(
                    organization=organization,
                    code__in=("muestra-concentrado", "muestra-esencia"),
                    is_active=True,
                )
            }
        except (Organization.DoesNotExist, Unit.DoesNotExist) as exc:
            raise CommandError(
                "Ejecute migrate, seed_i1_demo y seed_i1_catalog antes de seed_i2_demo."
            ) from exc

        required = {"muestra-concentrado", "muestra-esencia"}
        if set(materials) != required:
            raise CommandError(
                "Faltan materias primas de demostración; ejecute seed_i1_catalog antes de seed_i2_demo."
            )
        if any(material.base_unit_id != unit.pk for material in materials.values()):
            raise CommandError("Las materias primas de demostración deben mantener ml como unidad base.")

        recipe, _ = Recipe.objects.get_or_create(
            organization=organization,
            code="demo-cocktail-i2",
            defaults={"name": "Cóctel de la casa"},
        )
        if recipe.name not in {"Cóctel académico ficticio", "Cóctel de la casa"} or not recipe.is_active:
            raise CommandError("La receta de demostración existe con datos diferentes o está inactiva; no se modificó.")
        if recipe.name != "Cóctel de la casa":
            recipe.name = "Cóctel de la casa"
            recipe.save(update_fields=["name"])

        ingredients = (
            ("muestra-concentrado", Decimal("70.000000")),
            ("muestra-esencia", Decimal("5.000000")),
        )
        for material_code, quantity in ingredients:
            ingredient, _ = RecipeIngredient.objects.get_or_create(
                recipe=recipe,
                raw_material=materials[material_code],
                defaults={"quantity": quantity, "unit": unit, "is_active": True},
            )
            if (
                not ingredient.is_active
                or ingredient.quantity != quantity
                or ingredient.unit_id != unit.pk
            ):
                raise CommandError(
                    f"El ingrediente {material_code} existe con datos distintos; no se modificó."
                )

        self.stdout.write(self.style.SUCCESS(
            "Receta de demostración I2 lista; no se crearon movimientos ni se modificaron existencias."
        ))
