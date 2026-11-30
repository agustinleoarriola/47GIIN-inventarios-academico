"""Submodelo de consulta de materias primas ficticias para I1."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.access.models import Organization
from apps.units.fields import ExactDecimalField
from apps.units.models import Unit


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
        material = self.material if "material" in self._state.fields_cache else RawMaterial.objects.get(pk=self.material_id)
        unit = self.package_unit if "package_unit" in self._state.fields_cache else Unit.objects.get(pk=self.package_unit_id)
        if material.base_unit.dimension != unit.dimension:
            raise ValidationError({
                "package_unit": "La unidad comercial y la unidad base deben tener la misma magnitud."
            })

    def save(self, *args, **kwargs):
        # Cross-table dimension compatibility is validated before persistence.
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} — {self.material.name}"
