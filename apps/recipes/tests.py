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
        ingredient.quantity = Decimal("6")
        ingredient.save()
        ingredient.refresh_from_db()
        self.assertEqual(ingredient.raw_material_id, self.material.pk)
        self.assertEqual(ingredient.quantity, Decimal("6.000000"))
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=self.material,
                quantity=Decimal("1"),
                unit=self.ml,
            )

    def test_inactive_material_cannot_be_assigned_to_existing_ingredient(self):
        original = RecipeIngredient.objects.create(
            recipe=self.recipe, raw_material=self.material,
            quantity=Decimal("5"), unit=self.ml,
        )
        inactive = RawMaterial.objects.create(
            organization=self.org, code="inactiva", name="Materia inactiva",
            base_unit=self.ml,
        )
        inactive.is_active = False
        inactive.save(update_fields=["is_active"])
        original.raw_material = inactive
        with self.assertRaises(ValidationError):
            original.save()
        original.refresh_from_db()
        self.assertEqual(original.raw_material_id, self.material.pk)
        self.assertEqual(RecipeIngredient.objects.count(), 1)

    def test_inactive_historical_association_cannot_be_moved_to_another_recipe(self):
        ingredient = RecipeIngredient.objects.create(
            recipe=self.recipe,
            raw_material=self.material,
            quantity=Decimal("5"),
            unit=self.ml,
        )
        other_recipe = Recipe.objects.create(
            organization=self.org, code="otra-receta", name="Otra receta ficticia"
        )
        RawMaterial.objects.filter(pk=self.material.pk).update(is_active=False)

        ingredient.recipe = other_recipe
        # Reproducía el defecto: comprobar solo raw_material_id permitía mover
        # el ingrediente inactivo y crear otra asociación receta–materia prima.
        with self.assertRaises(ValidationError):
            ingredient.save()

        ingredient.refresh_from_db()
        self.assertEqual(ingredient.recipe_id, self.recipe.pk)
        self.assertEqual(ingredient.raw_material_id, self.material.pk)
        self.assertEqual(RecipeIngredient.objects.count(), 1)

    def test_recipe_organization_is_immutable_after_creation(self):
        self.recipe.organization = self.other_org
        with self.assertRaises(ValidationError):
            self.recipe.save()
        self.recipe.refresh_from_db()
        self.assertEqual(self.recipe.organization_id, self.org.pk)

    def test_raw_material_organization_is_immutable_after_creation(self):
        self.material.organization = self.other_org
        with self.assertRaises(ValidationError):
            self.material.save()
        self.material.refresh_from_db()
        self.assertEqual(self.material.organization_id, self.org.pk)

    def test_stale_material_instance_cannot_create_ingredient_after_deactivation(self):
        stale_active_instance = RawMaterial.objects.get(pk=self.material.pk)
        RawMaterial.objects.filter(pk=self.material.pk).update(is_active=False)
        self.assertTrue(stale_active_instance.is_active)
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=stale_active_instance,
                quantity=Decimal("5"),
                unit=self.ml,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

    def test_stale_cached_organization_cannot_bypass_tenant_validation(self):
        stale_material = RawMaterial.objects.get(pk=self.material.pk)
        RawMaterial.objects.filter(pk=self.material.pk).update(organization=self.other_org)
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=stale_material,
                quantity=Decimal("5"),
                unit=self.ml,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

    def test_stale_recipe_instance_cannot_bypass_persisted_organization_validation(self):
        stale_recipe = Recipe.objects.get(pk=self.recipe.pk)
        Recipe.objects.filter(pk=self.recipe.pk).update(organization=self.other_org)
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=stale_recipe,
                raw_material=self.material,
                quantity=Decimal("5"),
                unit=self.ml,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

    def test_stale_unit_instance_cannot_bypass_persisted_dimension_validation(self):
        stale_liter = Unit.objects.get(pk=self.liter.pk)
        Unit.objects.filter(pk=self.liter.pk).update(dimension=Unit.Dimension.MASS)
        with self.assertRaises(ValidationError):
            RecipeIngredient.objects.create(
                recipe=self.recipe,
                raw_material=self.material,
                quantity=Decimal("1"),
                unit=stale_liter,
            )
        self.assertEqual(RecipeIngredient.objects.count(), 0)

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
