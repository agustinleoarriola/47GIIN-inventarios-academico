from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models import QuerySet
from django.test import TestCase
from django.urls import reverse

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.units.models import Unit
from apps.units.services import convert_quantity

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
        self.assertEqual(convert_quantity(ingredient.quantity, ingredient.unit, self.ml), Decimal("700.000000"))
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
        # Reproduce un estado histórico ajeno al gestor público del catálogo.
        QuerySet(model=RawMaterial).filter(pk=self.material.pk).update(organization=self.other_org)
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


class RecipeCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="i1-demo", display_name="Barra Central")
        cls.other_org = Organization.objects.create(code="recipe-other-ui", display_name="Otra organización ficticia")
        cls.ml = Unit.objects.get(code="ml")
        cls.liter = Unit.objects.get(code="L")
        cls.gram = Unit.objects.get(code="g")
        cls.material = RawMaterial.objects.create(
            organization=cls.org, code="zumo-ui", name="Zumo ficticio", base_unit=cls.ml,
        )
        cls.foreign_material = RawMaterial.objects.create(
            organization=cls.other_org, code="foreign-ui", name="Materia de otro tenant", base_unit=cls.ml,
        )
        cls.responsable = get_user_model().objects.create_user(username="recipe-responsable")
        cls.admin = get_user_model().objects.create_user(username="recipe-admin")
        cls.bartender = get_user_model().objects.create_user(username="recipe-bartender")
        cls.responsable_membership = OrganizationMembership.objects.create(
            organization=cls.org, user=cls.responsable,
            profile=OrganizationMembership.Profile.RESPONSABLE,
        )
        OrganizationMembership.objects.create(
            organization=cls.org, user=cls.admin,
            profile=OrganizationMembership.Profile.ADMINISTRACION,
        )
        OrganizationMembership.objects.create(
            organization=cls.org, user=cls.bartender,
            profile=OrganizationMembership.Profile.BARTENDER,
        )

    def create_recipe(self, code="receta-ui"):
        return Recipe.objects.create(organization=self.org, code=code, name="Receta de la casa")

    def test_responsable_can_create_read_edit_and_soft_delete_recipe(self):
        self.client.force_login(self.responsable)
        create = self.client.post(reverse("recipes:recipe_create"), {"code": "gimlet-clasico", "name": "Gimlet clásico"})
        recipe = Recipe.objects.get(code="gimlet-clasico")
        self.assertRedirects(create, reverse("recipes:recipe_detail", args=[recipe.pk]))
        recipe_list = self.client.get(reverse("recipes:recipe_list"))
        self.assertContains(recipe_list, "Recetas")
        self.assertContains(recipe_list, "Gimlet clásico")
        self.assertNotContains(recipe_list, "fictici")
        self.assertContains(self.client.get(reverse("recipes:recipe_detail", args=[recipe.pk])), "Gimlet clásico")
        edit = self.client.post(reverse("recipes:recipe_update", args=[recipe.pk]), {"code": "gimlet-clasico", "name": "Gimlet actualizado"})
        self.assertRedirects(edit, reverse("recipes:recipe_detail", args=[recipe.pk]))
        recipe.refresh_from_db()
        self.assertEqual(recipe.name, "Gimlet actualizado")
        deactivate = self.client.post(reverse("recipes:recipe_deactivate", args=[recipe.pk]))
        self.assertRedirects(deactivate, reverse("recipes:recipe_list"))
        recipe.refresh_from_db()
        self.assertFalse(recipe.is_active)
        self.assertFalse(Recipe.objects.filter(pk=recipe.pk, is_active=True).exists())

    def test_responsable_can_add_edit_and_remove_ingredient_exactly(self):
        recipe = self.create_recipe()
        self.client.force_login(self.responsable)
        url = reverse("recipes:ingredient_create", args=[recipe.pk])
        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 200)
        self.assertIn(self.ml, get_response.context["form"].fields["unit"].queryset)
        response = self.client.post(url, {
            "raw_material": self.material.pk, "quantity": "0.700000", "unit": self.liter.pk,
        })
        ingredient = RecipeIngredient.objects.get(recipe=recipe)
        self.assertRedirects(response, reverse("recipes:recipe_detail", args=[recipe.pk]))
        self.assertEqual(ingredient.quantity, Decimal("0.700000"))
        edit_url = reverse("recipes:ingredient_update", args=[recipe.pk, ingredient.pk])
        response = self.client.post(edit_url, {
            "raw_material": self.material.pk, "quantity": "50.000000", "unit": self.ml.pk,
        })
        self.assertRedirects(response, reverse("recipes:recipe_detail", args=[recipe.pk]))
        ingredient.refresh_from_db()
        self.assertEqual(ingredient.quantity, Decimal("50.000000"))
        response = self.client.post(reverse("recipes:ingredient_delete", args=[recipe.pk, ingredient.pk]))
        self.assertRedirects(response, reverse("recipes:recipe_detail", args=[recipe.pk]))
        ingredient.refresh_from_db()
        self.assertFalse(ingredient.is_active)
        self.assertTrue(RecipeIngredient.objects.filter(pk=ingredient.pk).exists())

    def test_invalid_component_amount_precision_and_dimension_do_not_persist(self):
        recipe = self.create_recipe()
        self.client.force_login(self.responsable)
        url = reverse("recipes:ingredient_create", args=[recipe.pk])
        for quantity, unit in (("0", self.ml.pk), ("-1", self.ml.pk), ("0.7000009", self.liter.pk), ("1", self.gram.pk)):
            with self.subTest(quantity=quantity, unit=unit):
                response = self.client.post(url, {
                    "raw_material": self.material.pk, "quantity": quantity, "unit": unit,
                })
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
                self.assertEqual(RecipeIngredient.objects.filter(recipe=recipe).count(), 0)

    def test_invalid_ingredient_edit_preserves_the_persisted_component(self):
        recipe = self.create_recipe()
        ingredient = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("20"), unit=self.ml,
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("recipes:ingredient_update", args=[recipe.pk, ingredient.pk]),
            {"raw_material": self.material.pk, "quantity": "0.7000009", "unit": self.liter.pk},
        )
        self.assertEqual(response.status_code, 200)
        ingredient.refresh_from_db()
        self.assertEqual((ingredient.raw_material_id, ingredient.quantity, ingredient.unit_id),
                         (self.material.pk, Decimal("20.000000"), self.ml.pk))
        self.assertEqual(RecipeIngredient.objects.filter(recipe=recipe).count(), 1)

    def test_adding_duplicate_component_returns_validation_error_without_changes(self):
        recipe = self.create_recipe()
        existing = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("12"), unit=self.ml,
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("recipes:ingredient_create", args=[recipe.pk]),
            {"raw_material": self.material.pk, "quantity": "99", "unit": self.ml.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esta materia prima ya está incluida en la receta.")
        self.assertEqual(RecipeIngredient.objects.filter(recipe=recipe).count(), 1)
        existing.refresh_from_db()
        self.assertEqual((existing.raw_material_id, existing.quantity, existing.unit_id),
                         (self.material.pk, Decimal("12.000000"), self.ml.pk))

    def test_editing_component_to_duplicate_material_returns_error_and_preserves_rows(self):
        recipe = self.create_recipe()
        other_material = RawMaterial.objects.create(
            organization=self.org, code="otro-zumo-ui", name="Otro zumo ficticio", base_unit=self.ml,
        )
        first = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("12"), unit=self.ml,
        )
        second = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=other_material, quantity=Decimal("24"), unit=self.ml,
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("recipes:ingredient_update", args=[recipe.pk, first.pk]),
            {"raw_material": other_material.pk, "quantity": "36", "unit": self.ml.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esta materia prima ya está incluida en la receta.")
        self.assertEqual(RecipeIngredient.objects.filter(recipe=recipe).count(), 2)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(
            [(first.raw_material_id, first.quantity), (second.raw_material_id, second.quantity)],
            [(self.material.pk, Decimal("12.000000")), (other_material.pk, Decimal("24.000000"))],
        )

    def test_editing_only_ingredient_quantity_remains_valid(self):
        recipe = self.create_recipe()
        ingredient = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("12"), unit=self.ml,
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("recipes:ingredient_update", args=[recipe.pk, ingredient.pk]),
            {"raw_material": self.material.pk, "quantity": "18", "unit": self.ml.pk},
        )
        self.assertRedirects(response, reverse("recipes:recipe_detail", args=[recipe.pk]))
        ingredient.refresh_from_db()
        self.assertEqual((ingredient.raw_material_id, ingredient.quantity, ingredient.unit_id),
                         (self.material.pk, Decimal("18.000000"), self.ml.pk))

    def test_duplicate_recipe_code_is_rejected_without_changing_existing_recipe(self):
        recipe = self.create_recipe("ocupado")
        self.client.force_login(self.responsable)
        response = self.client.post(reverse("recipes:recipe_create"), {"code": "ocupado", "name": "Duplicada"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Recipe.objects.filter(organization=self.org, code="ocupado").count(), 1)
        recipe.refresh_from_db()
        self.assertEqual(recipe.name, "Receta de la casa")

    def test_foreign_recipe_ids_are_hidden_and_foreign_material_is_rejected(self):
        foreign_recipe = Recipe.objects.create(organization=self.other_org, code="foreign-recipe", name="Receta privada")
        recipe = self.create_recipe()
        self.client.force_login(self.responsable)
        for name, args in (("recipes:recipe_detail", [foreign_recipe.pk]), ("recipes:recipe_update", [foreign_recipe.pk]), ("recipes:recipe_deactivate", [foreign_recipe.pk])):
            url = reverse(name, args=args)
            response = self.client.get(url) if name != "recipes:recipe_deactivate" else self.client.post(url)
            self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.post(
            reverse("recipes:recipe_update", args=[foreign_recipe.pk]),
            {"code": "foreign-recipe", "name": "Cambio ajeno"},
        ).status_code, 404)
        response = self.client.get(reverse("recipes:recipe_list"))
        self.assertNotContains(response, "Receta privada")
        post = self.client.post(reverse("recipes:ingredient_create", args=[recipe.pk]), {
            "raw_material": self.foreign_material.pk, "quantity": "1", "unit": self.ml.pk,
        })
        self.assertEqual(post.status_code, 200)
        self.assertEqual(RecipeIngredient.objects.count(), 0)
        self.assertNotContains(post, "Materia de otro tenant")
        # Simula una fila inconsistente escrita fuera del ORM validado. La
        # lectura y las rutas por ID también deben respetar el tenant.
        inconsistent = RecipeIngredient.objects.bulk_create([RecipeIngredient(
            recipe=recipe, raw_material=self.foreign_material,
            quantity=Decimal("1"), unit=self.ml,
        )])[0]
        detail = self.client.get(reverse("recipes:recipe_detail", args=[recipe.pk]))
        self.assertNotContains(detail, "Materia de otro tenant")
        self.assertEqual(self.client.post(
            reverse("recipes:ingredient_delete", args=[recipe.pk, inconsistent.pk])
        ).status_code, 404)
        self.assertTrue(RecipeIngredient.objects.filter(pk=inconsistent.pk).exists())
        RecipeIngredient.objects.filter(pk=inconsistent.pk).delete()
        local_ingredient = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("5"), unit=self.ml,
        )
        response = self.client.post(
            reverse("recipes:ingredient_update", args=[recipe.pk, local_ingredient.pk]),
            {"raw_material": self.foreign_material.pk, "quantity": "6", "unit": self.ml.pk},
        )
        self.assertEqual(response.status_code, 200)
        local_ingredient.refresh_from_db()
        self.assertEqual(local_ingredient.raw_material_id, self.material.pk)
        self.assertEqual(local_ingredient.quantity, Decimal("5.000000"))

    def test_authorization_is_enforced_server_side_for_each_profile(self):
        recipe = self.create_recipe()
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("recipes:recipe_list")).status_code, 200)
        self.assertEqual(self.client.post(reverse("recipes:recipe_create"), {"code": "admin-no", "name": "No"}).status_code, 403)
        self.client.force_login(self.bartender)
        self.assertEqual(self.client.get(reverse("recipes:recipe_list")).status_code, 403)
        self.assertEqual(self.client.post(reverse("recipes:recipe_deactivate", args=[recipe.pk])).status_code, 403)
        self.client.logout()
        response = self.client.get(reverse("recipes:recipe_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_inactive_membership_is_denied(self):
        self.responsable_membership.is_active = False
        self.responsable_membership.save(update_fields=["is_active"])
        self.client.force_login(self.responsable)
        self.assertEqual(self.client.get(reverse("recipes:recipe_list")).status_code, 403)

    def test_soft_delete_preserves_ingredients_and_consultation_does_not_mutate_stock(self):
        recipe = self.create_recipe()
        ingredient = RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("700"), unit=self.ml,
        )
        self.client.force_login(self.responsable)
        from apps.units.models import MeasuredQuantity
        before_quantities = list(MeasuredQuantity.objects.values_list("pk", "amount", "unit_id"))
        before_materials = list(RawMaterial.objects.values_list("pk", "is_active"))
        response = self.client.get(reverse("recipes:recipe_detail", args=[recipe.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no modifica existencias")
        self.assertEqual(list(MeasuredQuantity.objects.values_list("pk", "amount", "unit_id")), before_quantities)
        self.assertEqual(list(RawMaterial.objects.values_list("pk", "is_active")), before_materials)
        self.client.post(reverse("recipes:recipe_deactivate", args=[recipe.pk]))
        self.assertTrue(RecipeIngredient.objects.filter(pk=ingredient.pk).exists())
        self.assertEqual(RecipeIngredient.objects.get(pk=ingredient.pk).raw_material_id, self.material.pk)
