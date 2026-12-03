"""Registro de preparaciones y snapshot histórico de los consumos."""
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from apps.access.models import Organization
from apps.catalog.models import RawMaterial
from apps.inventory.models import InventoryMovement
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.fields import ExactDecimalField
from apps.units.models import Unit


class Preparation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="preparations")
    recipe = models.ForeignKey(Recipe, on_delete=models.PROTECT, related_name="preparations")
    produced_quantity = models.PositiveIntegerField()
    occurred_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="preparations")

    class Meta:
        ordering = ("-occurred_at", "id")
        constraints = [models.CheckConstraint(condition=Q(produced_quantity__gt=0), name="preparation_qty_positive")]

    def clean(self):
        super().clean()
        recipe = Recipe.objects.filter(pk=self.recipe_id).first() if self.recipe_id else None
        organization = Organization.objects.filter(pk=self.organization_id).first() if self.organization_id else None
        if recipe and organization and recipe.organization_id != organization.pk:
            raise ValidationError({"recipe": "La receta debe pertenecer a la organización de la preparación."})


class PreparationConsumption(models.Model):
    """Snapshot de la línea aplicada y vínculo uno a uno al movimiento firmado."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    preparation = models.ForeignKey(Preparation, on_delete=models.PROTECT, related_name="consumptions")
    ingredient = models.ForeignKey(RecipeIngredient, on_delete=models.PROTECT, related_name="preparation_consumptions")
    material = models.ForeignKey(RawMaterial, on_delete=models.PROTECT, related_name="preparation_consumptions")
    recipe_quantity = ExactDecimalField(max_digits=24, decimal_places=6)
    recipe_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="preparation_consumptions")
    consumed_quantity = ExactDecimalField(max_digits=24, decimal_places=6)
    base_unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="preparation_base_consumptions")
    movement = models.OneToOneField(InventoryMovement, on_delete=models.PROTECT, related_name="preparation_consumption", null=True, blank=True)

    class Meta:
        ordering = ("id",)
        constraints = [
            models.CheckConstraint(condition=Q(recipe_quantity__gt=0), name="prep_recipe_qty_positive"),
            models.CheckConstraint(condition=Q(consumed_quantity__gt=0), name="prep_consumed_qty_positive"),
        ]

    def clean(self):
        super().clean()
        if self.preparation_id and self.material_id:
            organization_id = type(self.material).objects.filter(pk=self.material_id).values_list("organization_id", flat=True).first()
            preparation_org_id = type(self.preparation).objects.filter(pk=self.preparation_id).values_list("organization_id", flat=True).first()
            if organization_id != preparation_org_id:
                raise ValidationError({"material": "La materia prima debe pertenecer a la organización de la preparación."})
        if self.movement_id:
            movement_material = InventoryMovement.objects.filter(pk=self.movement_id).values_list("raw_material_id", flat=True).first()
            if movement_material != self.material_id:
                raise ValidationError({"movement": "El movimiento debe corresponder a la materia prima consumida."})

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("La instantánea de consumo es histórica e inmutable.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("La instantánea de consumo no se puede eliminar.")
