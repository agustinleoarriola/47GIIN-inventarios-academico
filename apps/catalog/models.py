"""Submodelo de consulta de materias primas para I1."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Q

from apps.access.models import Organization
from apps.units.fields import ExactDecimalField
from apps.units.models import Unit
from apps.units.exceptions import UnitConversionError
from apps.units.services import convert_quantity


class CatalogQuerySet(models.QuerySet):
    """Los cambios de relaciones y magnitudes requieren validación por instancia."""

    def update(self, **kwargs):
        protected = self.model.protected_update_fields
        if protected.intersection(kwargs):
            raise ValidationError("Usa save() para modificar relaciones o magnitudes del catálogo.")
        return super().update(**kwargs)

    def bulk_update(self, objs, fields, batch_size=None):
        if self.model.protected_update_fields.intersection(fields):
            raise ValidationError("Usa save() para modificar relaciones o magnitudes del catálogo.")
        return super().bulk_update(objs, fields, batch_size=batch_size)

    def bulk_create(self, objs, *args, **kwargs):
        raise ValidationError("Usa create() para validar cada registro del catálogo.")


def lock_persisted(instance, update_fields, fields):
    """Valida los valores que realmente quedarán escritos en una actualización parcial."""
    if instance.pk is None:
        return None
    persisted = type(instance).objects.select_for_update().filter(pk=instance.pk).values(*fields).first()
    if persisted is not None and update_fields is not None:
        for field in fields:
            if field not in update_fields and field.removesuffix("_id") not in update_fields:
                setattr(instance, field, persisted[field])
    return persisted


class RawMaterial(models.Model):
    objects = CatalogQuerySet.as_manager()
    protected_update_fields = frozenset({
        "organization", "organization_id", "base_unit", "base_unit_id", "minimum_stock",
        "target_stock", "replenishment_presentation", "replenishment_presentation_id",
    })
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="raw_materials"
    )
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    base_unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="raw_materials"
    )
    is_active = models.BooleanField(default=True)
    minimum_stock = ExactDecimalField("stock mínimo", max_digits=24, decimal_places=6, null=True, blank=True)
    target_stock = ExactDecimalField("stock objetivo", max_digits=24, decimal_places=6, null=True, blank=True)
    replenishment_presentation = models.ForeignKey(
        "CommercialPresentation", verbose_name="presentación de reposición", related_name="configured_materials",
        on_delete=models.PROTECT, null=True, blank=True,
    )


    class Meta:
        base_manager_name = "objects"
        ordering = ("name", "code")
        constraints = [
            models.UniqueConstraint(
                fields=("organization", "code"), name="uniq_material_code_org"
            ),
            models.CheckConstraint(
                name="complete_replenishment_thresholds",
                condition=Q(minimum_stock__isnull=True, target_stock__isnull=True, replenishment_presentation__isnull=True)
                | Q(minimum_stock__isnull=False, target_stock__isnull=False, replenishment_presentation__isnull=False,
                    minimum_stock__gte=0, target_stock__gt=models.F("minimum_stock")),
                violation_error_message="Introduce los tres valores o déjalos vacíos. El mínimo debe ser no negativo y el objetivo superior.",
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

    def validate_presentation(self):
        presentation = CommercialPresentation.objects.select_related("package_unit").filter(
            pk=self.replenishment_presentation_id, material_id=self.pk, is_active=True
        ).first()
        if presentation is None:
            raise ValidationError("Selecciona una presentación activa de esta materia prima.")
        try:
            quantity = convert_quantity(presentation.package_quantity, presentation.package_unit, self.base_unit)
        except UnitConversionError as exc:
            raise ValidationError("La presentación no tiene una equivalencia exacta en la unidad base.") from exc
        if quantity <= 0:
            raise ValidationError("La equivalencia debe ser positiva.")

    @property
    def replenishment_status(self):
        values = (self.minimum_stock, self.target_stock, self.replenishment_presentation_id)
        if all(value is None for value in values):
            return "Sin configurar"
        if not self.is_active or any(value is None for value in values):
            return "Suspendida"
        try:
            minimum, target = (
                self._meta.get_field(field).clean(getattr(self, field), self)
                for field in ("minimum_stock", "target_stock")
            )
            if minimum < 0 or target <= minimum:
                return "Suspendida"
            self.validate_presentation()
        except ValidationError:
            return "Suspendida"
        return "Configurada"

    @transaction.atomic
    def save(self, *args, **kwargs):
        persisted = lock_persisted(self, kwargs.get("update_fields"), (
            "organization_id", "base_unit_id", "minimum_stock", "target_stock",
            "replenishment_presentation_id", "is_active",
        ))
        if persisted is not None:
            if persisted["organization_id"] != self.organization_id:
                raise ValidationError({
                    "organization": "No se puede cambiar la organización de una materia prima existente."
                })
            if persisted["base_unit_id"] != self.base_unit_id:
                raise ValidationError({
                    "base_unit": "No se puede cambiar la unidad base de una materia prima existente."
                })
        if self.replenishment_presentation_id:
            values = ("minimum_stock", "target_stock", "replenishment_presentation_id")
            previous = tuple(persisted[field] for field in values) if persisted else None
            if previous != tuple(getattr(self, field) for field in values):
                if not self.is_active:
                    raise ValidationError("La materia prima debe estar activa para configurar la reposición.")
                self.validate_presentation()
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CommercialPresentation(models.Model):
    objects = CatalogQuerySet.as_manager()
    protected_update_fields = frozenset({
        "material", "material_id", "supplier", "supplier_id",
        "package_quantity", "package_unit", "package_unit_id",
    })
    material = models.ForeignKey(
        RawMaterial, on_delete=models.CASCADE, related_name="presentations"
    )
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    package_quantity = ExactDecimalField(max_digits=24, decimal_places=6)
    package_unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="commercial_presentations"
    )
    supplier = models.ForeignKey(
        "Supplier", verbose_name="proveedor", on_delete=models.PROTECT, related_name="presentations",
        null=True, blank=True,
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        base_manager_name = "objects"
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
        material = RawMaterial.objects.select_related("base_unit").filter(pk=self.material_id).first()
        unit = Unit.objects.filter(pk=self.package_unit_id).first()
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

    @transaction.atomic
    def save(self, *args, **kwargs):
        persisted = lock_persisted(self, kwargs.get("update_fields"), (
            "material_id", "supplier_id", "package_quantity", "package_unit_id",
        ))
        if persisted and persisted["material_id"] != self.material_id:
            raise ValidationError("No se puede trasladar una presentación existente a otra materia prima.")
        if self.supplier_id:
            supplier = Supplier.objects.select_for_update().get(pk=self.supplier_id)
            historical = persisted and persisted["supplier_id"] == self.supplier_id
            same_org = RawMaterial.objects.filter(pk=self.material_id, organization_id=supplier.organization_id).exists()
            if not same_org or (not historical and not supplier.is_active):
                raise ValidationError("Selecciona un proveedor activo de la misma organización.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} — {self.material.name}"


class SupplierQuerySet(CatalogQuerySet):
    def delete(self):
        raise ValidationError("Los proveedores se desactivan para conservar su historial.")


class Supplier(models.Model):
    protected_update_fields = frozenset({"organization", "organization_id"})
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="suppliers")
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    objects = SupplierQuerySet.as_manager()

    class Meta:
        base_manager_name = "objects"
        ordering = ("name", "code")
        constraints = [
            models.UniqueConstraint(fields=("organization", "code"), name="uniq_supplier_code_org")
        ]

    @transaction.atomic
    def save(self, *args, **kwargs):
        persisted = lock_persisted(self, kwargs.get("update_fields"), ("organization_id",))
        if persisted and persisted["organization_id"] != self.organization_id:
            raise ValidationError("No se puede cambiar la organización de un proveedor existente.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        return type(self).objects.filter(pk=self.pk).delete()

    def __str__(self):
        return self.name
