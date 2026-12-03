"""Registro de preparaciones y snapshot histórico de los consumos."""
import uuid
from contextvars import ContextVar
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

_PREPARATION_REGISTRATION_ID = ContextVar("preparation_registration_id", default=None)
_PREPARATION_REQUEST_WRITE_ID = ContextVar("preparation_request_write_id", default=None)


class PreparationQuerySet(models.QuerySet):
    """Preparations are created only by the atomic registration service."""

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Registre preparaciones mediante register_preparation().")


class Preparation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="preparations")
    recipe = models.ForeignKey(Recipe, on_delete=models.PROTECT, related_name="preparations")
    produced_quantity = models.PositiveIntegerField()
    occurred_at = models.DateTimeField(auto_now_add=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="preparations")
    objects = PreparationQuerySet.as_manager()

    class Meta:
        ordering = ("-occurred_at", "id")
        constraints = [models.CheckConstraint(condition=Q(produced_quantity__gt=0), name="preparation_qty_positive")]

    def clean(self):
        super().clean()
        recipe = Recipe.objects.filter(pk=self.recipe_id).first() if self.recipe_id else None
        organization = Organization.objects.filter(pk=self.organization_id).first() if self.organization_id else None
        if recipe and organization and recipe.organization_id != organization.pk:
            raise ValidationError({"recipe": "La receta debe pertenecer a la organización de la preparación."})

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Una preparación registrada es histórica e inmutable.")
        if _PREPARATION_REGISTRATION_ID.get() != str(self.pk):
            raise ValidationError("Registre preparaciones únicamente con el servicio atómico register_preparation().")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Una preparación registrada no se puede eliminar.")


class PreparationRequest(models.Model):
    """Persistent idempotency record, committed with its preparation."""
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="preparation_requests")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="preparation_requests")
    idempotency_key = models.CharField(max_length=128)
    request_fingerprint = models.CharField(max_length=64)
    preparation = models.OneToOneField(
        Preparation, on_delete=models.PROTECT, related_name="request_record", null=True, blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("organization", "idempotency_key"), name="uniq_prep_request_org_key"),
        ]
        ordering = ("created_at", "pk")

    def save(self, *args, **kwargs):
        context_id = f"{self.organization_id}:{self.idempotency_key}"
        if _PREPARATION_REQUEST_WRITE_ID.get() != context_id:
            raise ValidationError("Las solicitudes idempotentes solo se escriben durante register_preparation().")
        if self.pk:
            current = type(self).objects.filter(pk=self.pk).values(
                "organization_id", "actor_id", "idempotency_key", "request_fingerprint", "preparation_id",
            ).first()
            if current is None:
                raise ValidationError("La solicitud idempotente debe crearse desde register_preparation().")
            if (current["organization_id"] != self.organization_id or current["actor_id"] != self.actor_id or
                    current["idempotency_key"] != self.idempotency_key or
                    current["request_fingerprint"] != self.request_fingerprint or
                    current["preparation_id"] is not None or self.preparation_id is None):
                raise ValidationError("La solicitud idempotente es inmutable una vez vinculada.")
        elif self.preparation_id is not None:
            raise ValidationError("La solicitud debe vincularse a una preparación creada en la misma transacción.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("El historial de idempotencia no se puede eliminar.")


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
    movement = models.OneToOneField(InventoryMovement, on_delete=models.PROTECT, related_name="preparation_consumption")

    class Meta:
        ordering = ("id",)
        constraints = [
            models.CheckConstraint(condition=Q(recipe_quantity__gt=0), name="prep_recipe_qty_positive"),
            models.CheckConstraint(condition=Q(consumed_quantity__gt=0), name="prep_consumed_qty_positive"),
            models.UniqueConstraint(fields=("preparation", "ingredient"), name="uniq_prep_ingredient_consumption"),
        ]

    def clean(self):
        super().clean()
        if self.preparation_id and self.material_id and self.ingredient_id:
            prep = Preparation.objects.filter(pk=self.preparation_id).values(
                "organization_id", "recipe_id", "actor_id", "produced_quantity"
            ).first()
            ingredient = RecipeIngredient.objects.filter(pk=self.ingredient_id).values(
                "recipe_id", "raw_material_id", "quantity", "unit_id", "is_active"
            ).first()
            material = RawMaterial.objects.filter(pk=self.material_id).values(
                "organization_id", "base_unit_id"
            ).first()
            if not prep or not ingredient or not material:
                return
            if material["organization_id"] != prep["organization_id"]:
                raise ValidationError({"material": "La materia prima debe pertenecer a la organización de la preparación."})
            if (ingredient["recipe_id"] != prep["recipe_id"] or
                    ingredient["raw_material_id"] != self.material_id):
                raise ValidationError("El snapshot debe corresponder al ingrediente real de la receta preparada.")
            if not ingredient["is_active"]:
                raise ValidationError("No se puede registrar un ingrediente retirado en una nueva preparación.")
            if self.recipe_quantity != ingredient["quantity"] or self.recipe_unit_id != ingredient["unit_id"]:
                raise ValidationError("El snapshot debe conservar la cantidad y unidad persistidas de la receta.")
            if self.base_unit_id != material["base_unit_id"]:
                raise ValidationError({"base_unit": "El snapshot debe usar la unidad base persistida de la materia prima."})
        if self.movement_id:
            movement = InventoryMovement.objects.filter(pk=self.movement_id).values(
                "organization_id", "raw_material_id", "unit_id", "quantity", "movement_type", "actor_id", "source_reference"
            ).first()
            if movement:
                expected_reference = f"prep:{self.preparation_id}:line:{self.pk}:ingredient:{self.ingredient_id}"
                if (movement["organization_id"] != self.preparation.organization_id or
                        movement["raw_material_id"] != self.material_id or
                        movement["unit_id"] != self.base_unit_id or
                        movement["quantity"] != -self.consumed_quantity or
                        movement["movement_type"] != InventoryMovement.MovementType.CONSUMPTION or
                        movement["actor_id"] != self.preparation.actor_id or
                        movement["source_reference"] != expected_reference):
                    raise ValidationError({"movement": "El movimiento debe coincidir con preparación, actor, materia prima, unidad, cantidad y línea."})

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("La instantánea de consumo es histórica e inmutable.")
        if _PREPARATION_REGISTRATION_ID.get() != str(self.preparation_id):
            raise ValidationError("Los consumos solo se incorporan durante el registro atómico inicial de la preparación.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("La instantánea de consumo no se puede eliminar.")
