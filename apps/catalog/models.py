"""Submodelo de consulta de materias primas para I1."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.access.models import Organization
from apps.units.fields import ExactDecimalField
from apps.units.models import Unit
from apps.units.exceptions import UnitConversionError
from apps.units.services import convert_quantity


class RawMaterial(models.Model):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="raw_materials"
    )
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    base_unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="raw_materials"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("name", "code")
        constraints = [
            models.UniqueConstraint(
                fields=("organization", "code"), name="uniq_material_code_org"
            )
        ]
        verbose_name = "materia prima"
        verbose_name_plural = "materias primas"

    def clean(self):
        super().clean()
        is_base_unit = (
            Unit.objects.filter(pk=self.base_unit_id)
            .values_list("is_base", flat=True)
            .first()
            if self.base_unit_id
            else None
        )
        if is_base_unit is False:
            raise ValidationError({
                "base_unit": "La unidad base de la materia prima debe ser una unidad canónica (is_base=True)."
            })

    def save(self, *args, **kwargs):
        # A model-level check prevents ORM writes from bypassing the form's unit filter.
        # Organization is the tenant boundary: moving a persisted material would
        # invalidate references from recipes and other organization-scoped data.
        if self.pk:
            persisted = (
                type(self).objects.filter(pk=self.pk)
                .values("organization_id", "base_unit_id")
                .first()
            )
            if persisted is not None and persisted["organization_id"] != self.organization_id:
                raise ValidationError({
                    "organization": "No se puede cambiar la organización de una materia prima existente."
                })
            if persisted is not None and persisted["base_unit_id"] != self.base_unit_id:
                raise ValidationError({
                    "base_unit": "No se puede cambiar la unidad base de una materia prima existente."
                })
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CommercialPresentation(models.Model):
    material = models.ForeignKey(
        RawMaterial, on_delete=models.CASCADE, related_name="presentations"
    )
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    package_quantity = ExactDecimalField(max_digits=24, decimal_places=6)
    package_unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="commercial_presentations"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("material__name", "name", "code")
        constraints = [
            models.UniqueConstraint(
                fields=("material", "code"), name="uniq_presentation_code_material"
            ),
            models.CheckConstraint(
                condition=Q(package_quantity__gt=Decimal("0")),
                name="presentation_quantity_positive",
            ),
        ]
        verbose_name = "presentación comercial"
        verbose_name_plural = "presentaciones comerciales"

    def clean(self):
        super().clean()
        if not self.material_id or not self.package_unit_id:
            return
        material = (
            self.material
            if "material" in self._state.fields_cache
            else RawMaterial.objects.filter(pk=self.material_id).select_related("base_unit").first()
        )
        unit = (
            self.package_unit
            if "package_unit" in self._state.fields_cache
            else Unit.objects.filter(pk=self.package_unit_id).first()
        )
        # Missing foreign keys are reported by full_clean's field validation.
        if material is None or unit is None:
            return
        if material.base_unit.dimension != unit.dimension:
            raise ValidationError({
                "package_unit": "La unidad comercial y la unidad base deben tener la misma magnitud."
            })
        if not isinstance(self.package_quantity, Decimal) or not self.package_quantity.is_finite():
            return
        try:
            convert_quantity(self.package_quantity, unit, material.base_unit)
        except UnitConversionError as exc:
            raise ValidationError({
                "package_quantity": (
                    "La equivalencia en la unidad base no es representable con la precisión "
                    f"admitida: {exc}"
                )
            }) from exc

    def save(self, *args, **kwargs):
        # Cross-table dimension compatibility is validated before persistence.
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} — {self.material.name}"


class SupplierQuerySet(models.QuerySet):
    def delete(self):
        raise ValidationError("Los proveedores se desactivan para conservar su historial.")


class Supplier(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="suppliers")
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    objects = SupplierQuerySet.as_manager()

    class Meta:
        ordering = ("name", "code")
        constraints = [
            models.UniqueConstraint(fields=("organization", "code"), name="uniq_supplier_code_org")
        ]

    def delete(self, *args, **kwargs):
        return type(self).objects.filter(pk=self.pk).delete()

    def __str__(self):
        return self.name
