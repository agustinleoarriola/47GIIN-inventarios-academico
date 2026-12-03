"""Libro histórico e inmutable de movimientos; el saldo se deriva del libro."""
from decimal import Decimal
from contextvars import ContextVar
from contextlib import contextmanager

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.units.exceptions import UnitConversionError
from apps.units.fields import ExactDecimalField
from apps.units.models import Unit
from apps.units.services import convert_quantity

_PREPARATION_CONSUMPTION_WRITE = ContextVar("preparation_consumption_write", default=False)


@contextmanager
def preparation_consumption_write_context():
    token = _PREPARATION_CONSUMPTION_WRITE.set(True)
    try:
        yield
    finally:
        _PREPARATION_CONSUMPTION_WRITE.reset(token)


class ImmutableMovementQuerySet(models.QuerySet):
    """Block ordinary bulk ORM mutations; PostgreSQL trigger is the final guard."""

    def update(self, **kwargs):
        raise ValidationError("Los movimientos históricos son inmutables.")

    def delete(self):
        raise ValidationError("Los movimientos históricos no se pueden eliminar.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Los movimientos históricos son inmutables.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Use record_movement() o el comando de carga inicial para registrar movimientos.")


class InventoryMovement(models.Model):
    """Evento de stock firmado, guardado en la unidad base de la materia prima.

    Las cantidades de entrada son positivas, las salidas negativas y los
    ajustes pueden tener cualquiera de los signos, pero nunca ser cero.
    """

    class MovementType(models.TextChoices):
        INITIAL = "initial", "Stock inicial"
        IN = "in", "Entrada"
        OUT = "out", "Salida"
        CONSUMPTION = "consumption", "Consumo de preparación"
        ADJUSTMENT = "adjustment", "Ajuste"

    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="inventory_movements"
    )
    raw_material = models.ForeignKey(
        RawMaterial, on_delete=models.PROTECT, related_name="inventory_movements"
    )
    quantity = ExactDecimalField(max_digits=24, decimal_places=6)
    unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="inventory_movements"
    )
    movement_type = models.CharField(max_length=16, choices=MovementType.choices)
    occurred_at = models.DateTimeField(default=timezone.now)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inventory_movements",
        null=True,
        blank=True,
    )
    actor_label = models.CharField(max_length=160, default="Sistema")
    source_reference = models.CharField(max_length=160)

    objects = ImmutableMovementQuerySet.as_manager()

    class Meta:
        ordering = ("occurred_at", "pk")
        constraints = [
            models.CheckConstraint(
                condition=~Q(quantity=Decimal("0")), name="movement_quantity_nonzero"
            ),
            models.CheckConstraint(
                condition=(~Q(movement_type__in=("initial", "in")) | Q(quantity__gt=Decimal("0"))),
                name="movement_in_positive",
            ),
            models.CheckConstraint(
                condition=(~Q(movement_type__in=("out", "consumption")) | Q(quantity__lt=Decimal("0"))),
                name="movement_out_negative",
            ),
            models.UniqueConstraint(
                fields=("organization", "source_reference"),
                name="uniq_movement_org_source_ref",
            ),
        ]
        verbose_name = "movimiento de inventario"
        verbose_name_plural = "movimientos de inventario"

    def clean(self):
        super().clean()
        if not (self.organization_id and self.raw_material_id and self.unit_id):
            return
        # Always validate against fresh persisted rows, not possibly stale FK caches.
        material = RawMaterial.objects.select_related("base_unit").filter(pk=self.raw_material_id).first()
        unit = Unit.objects.filter(pk=self.unit_id).first()
        organization = Organization.objects.filter(pk=self.organization_id).first()
        if not material or not unit or not organization:
            return  # Field/FK validation reports missing references.
        if material.organization_id != organization.pk:
            raise ValidationError({"raw_material": "La materia prima debe pertenecer a la organización del movimiento."})
        if not organization.is_active:
            raise ValidationError({"organization": "No se pueden registrar movimientos para una organización inactiva."})
        if not material.is_active and not (self.pk and type(self).objects.filter(pk=self.pk).exists()):
            raise ValidationError({"raw_material": "No se pueden registrar movimientos nuevos para una materia prima inactiva."})
        if unit.pk != material.base_unit_id or not unit.is_base:
            raise ValidationError({"unit": "El movimiento debe expresarse en la unidad base canónica de la materia prima."})
        if self.actor_id:
            member = OrganizationMembership.objects.filter(
                organization_id=organization.pk,
                user_id=self.actor_id,
                user__is_active=True,
                is_active=True,
                organization__is_active=True,
            ).values_list("profile", flat=True).first()
            is_responsable = member == OrganizationMembership.Profile.RESPONSABLE
            is_preparation = (
                self.movement_type == self.MovementType.CONSUMPTION
                and _PREPARATION_CONSUMPTION_WRITE.get()
                and self._matches_preparation_record(material)
                and member == OrganizationMembership.Profile.BARTENDER
            )
            if not (is_responsable or is_preparation):
                raise ValidationError({"actor": "El actor requiere membresía activa autorizada para este movimiento."})
        elif self.movement_type != self.MovementType.INITIAL or not self.source_reference.startswith("t14-initial:"):
            raise ValidationError({"actor": "Solo la carga inicial controlada puede registrarse sin un actor humano."})
        if self.quantity is None:
            return
        if not isinstance(self.quantity, Decimal) or not self.quantity.is_finite():
            return
        if self.quantity == 0:
            raise ValidationError({"quantity": "La cantidad del movimiento no puede ser cero."})
        if self.movement_type in (self.MovementType.INITIAL, self.MovementType.IN) and self.quantity < 0:
            raise ValidationError({"quantity": "Los movimientos de entrada requieren una cantidad positiva."})
        if self.movement_type in (self.MovementType.OUT, self.MovementType.CONSUMPTION) and self.quantity > 0:
            raise ValidationError({"quantity": "Los movimientos de salida y consumo requieren una cantidad negativa."})
        try:
            convert_quantity(self.quantity.copy_abs(), unit, material.base_unit)
        except (UnitConversionError, TypeError, ValueError) as exc:
            raise ValidationError({"quantity": f"La cantidad debe ser exacta y representable: {exc}"}) from exc

    def _matches_preparation_record(self, material):
        """Only a movement matching an actual, authorized preparation may be consumed."""
        import re
        from apps.preparations.models import Preparation
        from apps.recipes.models import RecipeIngredient
        from apps.units.services import convert_quantity

        match = re.fullmatch(r"prep:([0-9a-fA-F-]{36}):line:([0-9a-fA-F-]{36}):ingredient:(\d+)", self.source_reference or "")
        if not match:
            return False
        preparation_id, _consumption_id, ingredient_id = match.groups()
        prep = Preparation.objects.filter(pk=preparation_id).values(
            "organization_id", "recipe_id", "actor_id", "produced_quantity"
        ).first()
        ingredient = RecipeIngredient.objects.filter(
            pk=ingredient_id, is_active=True
        ).values("recipe_id", "raw_material_id", "quantity", "unit_id").first()
        if not prep or not ingredient:
            return False
        if (prep["organization_id"] != self.organization_id or prep["actor_id"] != self.actor_id or
                ingredient["recipe_id"] != prep["recipe_id"] or
                ingredient["raw_material_id"] != self.raw_material_id or
                material.organization_id != self.organization_id or
                material.base_unit_id != self.unit_id):
            return False
        try:
            recipe_unit = Unit.objects.get(pk=ingredient["unit_id"])
            expected = convert_quantity(ingredient["quantity"], recipe_unit, material.base_unit)
            expected *= prep["produced_quantity"]
            expected = convert_quantity(expected, material.base_unit, material.base_unit)
        except (UnitConversionError, TypeError, ValueError):
            return False
        return self.quantity == -expected

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Los movimientos históricos son inmutables; registre un movimiento compensatorio.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Los movimientos históricos no se pueden eliminar.")

    def __str__(self):
        return f"{self.get_movement_type_display()}: {self.quantity} {self.unit_id} — {self.raw_material_id}"
