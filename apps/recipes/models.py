"""Submodelo persistente de recetas e ingredientes; no incluye su CRUD."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.access.models import Organization
from apps.catalog.models import RawMaterial
from apps.units.exceptions import UnitConversionError
from apps.units.fields import ExactDecimalField
from apps.units.models import Unit
from apps.units.services import convert_quantity


class Recipe(models.Model):
    """Receta identificada por un código único dentro de su organización."""

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="recipes"
    )
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("name", "code")
        constraints = [
            models.UniqueConstraint(
                fields=("organization", "code"), name="uniq_recipe_code_org"
            ),
        ]
        verbose_name = "receta"
        verbose_name_plural = "recetas"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class RecipeIngredient(models.Model):
    """Cantidad de una materia prima expresada en unidad compatible.

    La unidad y cantidad se conservan como se definieron para la receta. No se
    mantiene un saldo ni se ejecutan consumos desde este modelo.
    """

    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name="ingredients"
    )
    raw_material = models.ForeignKey(
        RawMaterial, on_delete=models.PROTECT, related_name="recipe_ingredients"
    )
    quantity = ExactDecimalField(max_digits=24, decimal_places=6)
    unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="recipe_ingredients"
    )

    class Meta:
        ordering = ("recipe_id", "raw_material__code")
        constraints = [
            models.UniqueConstraint(
                fields=("recipe", "raw_material"), name="uniq_material_recipe"
            ),
            models.CheckConstraint(
                condition=Q(quantity__gt=Decimal("0")),
                name="recipe_ingredient_quantity_positive",
            ),
        ]
        verbose_name = "ingrediente de receta"
        verbose_name_plural = "ingredientes de receta"

    def clean(self):
        super().clean()
        if not (self.recipe_id and self.raw_material_id and self.unit_id):
            return

        recipe = self.recipe if "recipe" in self._state.fields_cache else (
            Recipe.objects.select_related("organization").filter(pk=self.recipe_id).first()
        )
        material = self.raw_material if "raw_material" in self._state.fields_cache else (
            RawMaterial.objects.select_related("organization", "base_unit")
            .filter(pk=self.raw_material_id).first()
        )
        unit = self.unit if "unit" in self._state.fields_cache else (
            Unit.objects.filter(pk=self.unit_id).first()
        )
        # Django's FK validation reports missing references; there is no
        # cross-table validation to perform when a reference no longer exists.
        if recipe is None or material is None or unit is None:
            return

        if recipe.organization_id != material.organization_id:
            raise ValidationError({
                "raw_material": "La materia prima debe pertenecer a la organización de la receta."
            })

        # A soft-deleted material cannot be added to a new recipe component.
        # Existing ingredient rows remain valid and are protected from hard deletion.
        if not material.is_active and self._state.adding:
            raise ValidationError({
                "raw_material": "Solo se pueden asociar materias primas activas a nuevos ingredientes."
            })

        if unit.dimension != material.base_unit.dimension:
            raise ValidationError({
                "unit": "La unidad del ingrediente debe tener la misma magnitud que la unidad base de la materia prima."
            })

        if not isinstance(self.quantity, Decimal) or not self.quantity.is_finite():
            return
        try:
            convert_quantity(self.quantity, unit, material.base_unit)
        except (UnitConversionError, TypeError, ValueError) as exc:
            raise ValidationError({
                "quantity": f"La cantidad no se puede expresar exactamente en la unidad base: {exc}"
            }) from exc

    def save(self, *args, **kwargs):
        # Model-level validation protects ordinary ORM save()/create() paths;
        # bulk_create and direct SQL bypass model validation and are not used here.
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity} {self.unit.code} — {self.raw_material.name}"
