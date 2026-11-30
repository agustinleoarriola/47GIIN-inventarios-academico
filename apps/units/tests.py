"""Pruebas PT-I1-07 a PT-I1-09 y restricciones de unidades."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase

from .exceptions import IncompatibleDimensions, NonRepresentableQuantity
from .models import MeasuredQuantity, Unit
from .services import convert_quantity


class UnitConversionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ml = Unit.objects.get(code="ml")
        cls.liter = Unit.objects.get(code="L")
        cls.gram = Unit.objects.get(code="g")
        cls.each = Unit.objects.get(code="unidad")

    def test_pt_i1_07_exact_liters_to_milliliters(self):
        sample = MeasuredQuantity.objects.create(amount=Decimal("0.7"), unit=self.liter)
        restored = MeasuredQuantity.objects.get(pk=sample.pk)
        self.assertEqual(restored.amount, Decimal("0.700000"))
        self.assertEqual(convert_quantity(restored.amount, restored.unit, self.ml), Decimal("700.000000"))

    def test_pt_i1_08_exact_small_liter_quantity_to_milliliters(self):
        sample = MeasuredQuantity.objects.create(amount=Decimal("0.05"), unit=self.liter)
        restored = MeasuredQuantity.objects.get(pk=sample.pk)
        self.assertEqual(restored.amount, Decimal("0.050000"))
        self.assertEqual(convert_quantity(restored.amount, restored.unit, self.ml), Decimal("50.000000"))

    def test_pt_i1_09_decimal_values_round_trip_as_postgresql_numeric(self):
        sample = MeasuredQuantity.objects.create(amount=Decimal("0.700000"), unit=self.liter)
        restored = MeasuredQuantity.objects.get(pk=sample.pk)
        self.assertEqual(restored.amount, Decimal("0.700000"))
        self.assertEqual(restored.unit.factor_to_base, Decimal("1000.000000000000"))
        self.assertEqual(connection.vendor, "postgresql")
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT data_type FROM information_schema.columns "
                "WHERE table_schema = current_schema() "
                "AND table_name = %s AND column_name = %s",
                ["units_measuredquantity", "amount"],
            )
            self.assertEqual(cursor.fetchone()[0], "numeric")
            cursor.execute(
                "SELECT pg_typeof(amount)::text FROM units_measuredquantity WHERE id = %s",
                [sample.pk],
            )
            self.assertEqual(cursor.fetchone()[0], "numeric")

    def test_incompatible_dimensions_are_rejected(self):
        with self.assertRaises(IncompatibleDimensions):
            convert_quantity(Decimal("1"), self.liter, self.gram)
        with self.assertRaises(IncompatibleDimensions):
            convert_quantity(Decimal("1"), self.gram, self.each)

    def test_float_is_rejected(self):
        with self.assertRaises(TypeError):
            convert_quantity(0.7, self.liter, self.ml)

    def test_nonrepresentable_scale_is_rejected_without_rounding(self):
        third_of_ml = Unit.objects.create(
            code="three-ml",
            name="unidad de 3 ml (prueba)",
            dimension=Unit.Dimension.VOLUME,
            factor_to_base=Decimal("3"),
            is_base=False,
        )
        with self.assertRaises(NonRepresentableQuantity):
            convert_quantity(Decimal("1"), self.ml, third_of_ml)

    def test_zero_and_negative_factors_are_rejected_by_database(self):
        for code, factor in (("bad-zero", Decimal("0")), ("bad-negative", Decimal("-1"))):
            with self.subTest(factor=factor):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        Unit.objects.create(
                            code=code,
                            name="Unidad inválida de prueba",
                            dimension=Unit.Dimension.VOLUME,
                            factor_to_base=factor,
                            is_base=False,
                        )

    def test_duplicate_base_unit_for_dimension_is_rejected(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Unit.objects.create(
                    code="ml2",
                    name="Mililitro duplicado",
                    dimension=Unit.Dimension.VOLUME,
                    factor_to_base=Decimal("1"),
                    is_base=True,
                )

    def test_measured_quantity_create_rejects_scale_that_numeric_would_round(self):
        with self.assertRaises(ValidationError):
            MeasuredQuantity.objects.create(amount=Decimal("0.7000009"), unit=self.liter)

    def test_measured_quantity_queryset_update_rejects_excess_scale(self):
        sample = MeasuredQuantity.objects.create(amount=Decimal("0.7"), unit=self.liter)
        with self.assertRaises(ValidationError):
            MeasuredQuantity.objects.filter(pk=sample.pk).update(
                amount=Decimal("0.7000009")
            )

    def test_measured_quantity_bulk_create_rejects_excess_scale(self):
        with self.assertRaises(ValidationError):
            MeasuredQuantity.objects.bulk_create([
                MeasuredQuantity(amount=Decimal("0.7000009"), unit=self.liter)
            ])
