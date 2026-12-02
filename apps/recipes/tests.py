from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import TestCase

from apps.access.models import Organization
from apps.catalog.models import RawMaterial
from apps.units.models import Unit

from .models import Recipe, RecipeIngredient


class RecipeModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(
            code="recipes-demo", display_name="Organización ficticia de recetas"
        )
        cls.other_org = Organization.objects.create(
            code="recipes-other", display_name="Otra organización ficticia"
        )
        cls.ml = Unit.objects.get(code="ml")
        cls.gram = Unit.objects.get(code="g")
        cls.liter = Unit.objects.get(code="L")
        cls.material = RawMaterial.objects.create(
            organization=cls.org,
            code="zumo-ficticio",
            name="Zumo ficticio",
            base_unit=cls.ml,
        )
        cls.recipe = Recipe.objects.create(
            organization=cls.org, code="receta-demo", name="Receta ficticia"
        )

    def test_recipe_code_is_unique_per_organization_but_scoped_by_org(self):
        with self.assertRaises(ValidationError):
            Recipe.objects.create(
                organization=self.org, code="receta-demo", name="Duplicada"
            )
        other = Recipe.objects.create(
            organization=self.other_org, code="receta-demo", name="Otra receta"
        )
        self.assertEqual(other.organization, self.other_org)

    def test_database_enforces_recipe_code_uniqueness(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Recipe.objects.bulk_create([
                Recipe(organization=self.org, code="receta-demo", name="Duplicada")
            ])

    def test_ingredient_persists_exact_decimal_and_numeric_column(self):
        ingredient = RecipeIngredient.objects.create(
            recipe=self.recipe,
            raw_material=self.material,
            quantity=Decimal("0.700000"),
            unit=self.liter,
        )
        ingredient.refresh_from_db()
        self.assertEqual(ingredient.quantity, Decimal("0.700000"))
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT data_type, numeric_precision, numeric_scale "
                "FROM information_schema.columns "
                "WHERE table_name = %s AND column_name = %s",
                [RecipeIngredient._meta.db_table, "quantity"],
            )
            self.assertEqual(cursor.fetchone(), ("numeric", 24, 6))

    def test_ingredient_must_be_positive_and_exactly_representable(self):
        for quantity in (Decimal("0"), Decimal("-0.1"), Decimal("0.7000009")):
            with self.subTest(quantity=quantity), self.assertRaises(ValidationError):
                RecipeIngredient.objects.create(
                    recipe=self.recipe,
                    raw_material=self.material,
                    quantity=quantity,
                    unit=self.liter,
                )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

    def test_incompatible_unit_is_rejected(self):
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=self.material,
                quantity=Decimal("1"),
                unit=self.gram,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

    def test_ingredient_must_match_recipe_organization(self):
        other_material = RawMaterial.objects.create(
            organization=self.other_org,
            code="otro-zumo",
            name="Otro zumo ficticio",
            base_unit=self.ml,
        )
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=other_material,
                quantity=Decimal("5"),
                unit=self.ml,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

    def test_duplicate_material_within_recipe_is_rejected(self):
        RecipeIngredient.objects.create(
            recipe=self.recipe,
            raw_material=self.material,
            quantity=Decimal("10"),
            unit=self.ml,
        )
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=self.material,
                quantity=Decimal("20"),
                unit=self.ml,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 1)

    def test_inactive_material_cannot_be_added_but_existing_reference_is_preserved(self):
        ingredient = RecipeIngredient.objects.create(
            recipe=self.recipe,
            raw_material=self.material,
            quantity=Decimal("5"),
            unit=self.ml,
        )
        self.material.is_active = False
        self.material.save(update_fields=["is_active"])
        self.assertTrue(RecipeIngredient.objects.filter(pk=ingredient.pk).exists())
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=self.material,
                quantity=Decimal("1"),
                unit=self.ml,
            )

    def test_database_constraints_reject_nonpositive_amount_and_duplicate(self):
        ingredient = RecipeIngredient.objects.create(
            recipe=self.recipe,
            raw_material=self.material,
            quantity=Decimal("1"),
            unit=self.ml,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            RecipeIngredient.objects.filter(pk=ingredient.pk).update(quantity=Decimal("0"))

        another_material = RawMaterial.objects.create(
            organization=self.org,
            code="otra-materia",
            name="Otra materia ficticia",
            base_unit=self.ml,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            RecipeIngredient.objects.bulk_create([RecipeIngredient(
                recipe=self.recipe,
                raw_material=another_material,
                quantity=Decimal("1"),
                unit=self.ml,
                ), RecipeIngredient(
                recipe=self.recipe,
                raw_material=another_material,
                quantity=Decimal("2"),
                unit=self.ml,
                )])
