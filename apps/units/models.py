"""Unidades normalizadas y cantidad persistida para validación técnica de I1."""
from decimal import Decimal

from django.db import models
from django.db.models import Q

from .fields import ExactDecimalField


class Unit(models.Model):
    class Dimension(models.TextChoices):
        VOLUME = "volume", "Volumen"
        MASS = "mass", "Masa"
        COUNT = "count", "Conteo"

    code = models.CharField(max_length=12, primary_key=True)
    name = models.CharField(max_length=40)
    dimension = models.CharField(max_length=12, choices=Dimension.choices)
    factor_to_base = ExactDecimalField(max_digits=24, decimal_places=12)
    is_base = models.BooleanField(default=False)

    class Meta:
        ordering = ("dimension", "code")
        constraints = [
            models.CheckConstraint(
                condition=Q(factor_to_base__gt=Decimal("0")),
                name="unit_factor_positive",
            ),
            models.CheckConstraint(
                condition=Q(is_base=False) | Q(factor_to_base=Decimal("1")),
                name="base_unit_factor_one",
            ),
            models.UniqueConstraint(
                fields=("dimension",),
                condition=Q(is_base=True),
                name="uniq_base_unit_dimension",
            ),
        ]
        verbose_name = "unidad"
        verbose_name_plural = "unidades"

    def __str__(self):
        return f"{self.name} ({self.code})"


class MeasuredQuantity(models.Model):
    """Medida genérica persistida; no representa aún un producto o catálogo."""
    amount = ExactDecimalField(max_digits=24, decimal_places=6)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="quantities")

    class Meta:
        ordering = ("pk",)
        verbose_name = "cantidad medida"
        verbose_name_plural = "cantidades medidas"

    def save(self, *args, **kwargs):
        # QuerySet.create()/instance.save() must reject excess scale before
        # PostgreSQL NUMERIC(24,6) can silently round the input.
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.amount} {self.unit.code}"
