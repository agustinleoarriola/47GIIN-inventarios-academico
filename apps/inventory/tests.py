from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.models import Unit

from .models import InventoryMovement
from .services import record_movement, stock_balance


class InventoryMovementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="i1-demo", display_name="Organización académica ficticia")
        cls.other_org = Organization.objects.create(code="inventory-other", display_name="Otra organización ficticia")
        cls.ml = Unit.objects.get(code="ml")
        cls.liter = Unit.objects.get(code="L")
        cls.gram = Unit.objects.get(code="g")
        cls.material = RawMaterial.objects.create(
            organization=cls.org, code="muestra-concentrado", name="Concentrado ficticio", base_unit=cls.ml,
        )
        cls.second_material = RawMaterial.objects.create(
            organization=cls.org, code="muestra-esencia", name="Esencia ficticia", base_unit=cls.ml,
        )
        cls.foreign_material = RawMaterial.objects.create(
            organization=cls.other_org, code="foreign-stock", name="Materia prima ficticia externa", base_unit=cls.ml,
        )
        cls.user = get_user_model().objects.create_user(username="inventory-responsable")
        cls.bartender = get_user_model().objects.create_user(username="inventory-bartender")
        OrganizationMembership.objects.create(
            organization=cls.org, user=cls.user, profile=OrganizationMembership.Profile.RESPONSABLE,
        )
        OrganizationMembership.objects.create(
            organization=cls.org, user=cls.bartender, profile=OrganizationMembership.Profile.BARTENDER,
        )

    def make_movement(self, **overrides):
        values = {
            "organization": self.org,
            "raw_material": self.material,
            "quantity": Decimal("250.125000"),
            "unit": self.ml,
            "movement_type": InventoryMovement.MovementType.INITIAL,
            "actor": self.user,
            "actor_label": self.user.username,
            "source_reference": "test:initial:one",
        }
        values.update(overrides)
        return InventoryMovement.objects.create(**values)

    def test_initial_movement_recovers_exact_decimal_and_derives_balance(self):
        movement = self.make_movement(quantity=Decimal("700.000000"))
        recovered = InventoryMovement.objects.get(pk=movement.pk)
        self.assertEqual(recovered.quantity, Decimal("700.000000"))
        self.assertEqual(recovered.unit_id, "ml")
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("700.000000"))
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT data_type, numeric_precision, numeric_scale FROM information_schema.columns "
                "WHERE table_name = 'inventory_inventorymovement' AND column_name = 'quantity'"
            )
            self.assertEqual(cursor.fetchone(), ("numeric", 24, 6))

    def test_signed_movements_reconcile_with_derived_balance(self):
        self.make_movement(quantity=Decimal("1000.000000"))
        InventoryMovement.objects.create(
            organization=self.org, raw_material=self.material, quantity=Decimal("-125.250000"),
            unit=self.ml, movement_type=InventoryMovement.MovementType.OUT,
            actor=self.user, actor_label=self.user.username, source_reference="test:out:one",
        )
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("874.750000"))

    def test_invalid_zero_negative_entry_excess_scale_and_incompatible_unit_are_rejected(self):
        cases = (
            {"quantity": Decimal("0.000000")},
            {"quantity": Decimal("-1.000000")},
            {"quantity": Decimal("1.0000009")},
            {"unit": self.gram},
        )
        for index, overrides in enumerate(cases):
            with self.subTest(overrides=overrides):
                overrides["source_reference"] = f"test:invalid:{index}"
                with self.assertRaises(ValidationError):
                    self.make_movement(**overrides)
        self.assertEqual(InventoryMovement.objects.count(), 0)

    def test_organization_mismatch_and_noncanonical_or_wrong_base_unit_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.make_movement(raw_material=self.foreign_material, source_reference="test:foreign")
        with self.assertRaises(ValidationError):
            self.make_movement(unit=self.liter, source_reference="test:non-base")
        self.assertEqual(InventoryMovement.objects.count(), 0)

    def test_balance_lookup_rechecks_persisted_organization_not_stale_material_instance(self):
        material = RawMaterial.objects.get(pk=self.material.pk)
        self.make_movement()
        RawMaterial.objects.filter(pk=material.pk).update(organization=self.other_org)
        with self.assertRaises(ValidationError):
            stock_balance(organization=self.org, material=material)

    def test_actor_must_have_active_responsable_membership(self):
        with self.assertRaises(ValidationError):
            self.make_movement(actor=self.bartender)
        with self.assertRaises(PermissionDenied):
            record_movement(
                organization=self.org, material=self.material, actor=self.bartender,
                quantity=Decimal("1.000000"), movement_type=InventoryMovement.MovementType.IN,
                source_reference="test:denied-service",
            )
        self.assertEqual(InventoryMovement.objects.count(), 0)

    def test_authorized_service_writes_and_inactive_membership_is_denied(self):
        movement = record_movement(
            organization=self.org, material=self.material, actor=self.user,
            quantity=Decimal("15.250000"), movement_type=InventoryMovement.MovementType.IN,
            source_reference="test:service:authorized",
        )
        self.assertEqual(movement.actor_id, self.user.pk)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("15.250000"))
        OrganizationMembership.objects.filter(organization=self.org, user=self.user).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            record_movement(
                organization=self.org, material=self.material, actor=self.user,
                quantity=Decimal("1.000000"), movement_type=InventoryMovement.MovementType.IN,
                source_reference="test:service:inactive",
            )
        self.assertEqual(InventoryMovement.objects.count(), 1)

    def test_references_are_unique_per_organization(self):
        self.make_movement()
        with self.assertRaises(ValidationError):
            self.make_movement(raw_material=self.second_material)
        self.assertEqual(InventoryMovement.objects.count(), 1)

    def test_movement_is_immutable_through_model_queryset_and_postgresql_trigger(self):
        movement = self.make_movement()
        movement.quantity = Decimal("1.000000")
        with self.assertRaises(ValidationError):
            movement.save()
        with self.assertRaises(ValidationError):
            InventoryMovement.objects.filter(pk=movement.pk).update(quantity=Decimal("1.000000"))
        with self.assertRaises(ValidationError):
            movement.delete()
        with self.assertRaises(ValidationError):
            InventoryMovement.objects.filter(pk=movement.pk).delete()
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                with self.connections_cursor() as cursor:
                    cursor.execute(
                        "UPDATE inventory_inventorymovement SET quantity = 1 WHERE id = %s", [movement.pk]
                    )
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                with self.connections_cursor() as cursor:
                    cursor.execute("DELETE FROM inventory_inventorymovement WHERE id = %s", [movement.pk])
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                with self.connections_cursor() as cursor:
                    cursor.execute("TRUNCATE TABLE inventory_inventorymovement")
        movement.refresh_from_db()
        self.assertEqual(movement.quantity, Decimal("250.125000"))
        self.assertEqual(InventoryMovement.objects.count(), 1)

    @staticmethod
    def connections_cursor():
        from django.db import connection
        return connection.cursor()

    def test_initial_stock_command_is_idempotent_and_refuses_other_organization(self):
        call_command("seed_i2_initial_stock", verbosity=0)
        call_command("seed_i2_initial_stock", verbosity=0)
        self.assertEqual(InventoryMovement.objects.count(), 2)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("2000.000000"))
        self.assertEqual(stock_balance(organization=self.org, material=self.second_material), Decimal("500.000000"))
        with self.assertRaises(CommandError):
            call_command("seed_i2_initial_stock", organization_code=self.other_org.code, verbosity=0)
        self.assertEqual(InventoryMovement.objects.count(), 2)

    def test_recipe_read_and_edit_do_not_change_movement_or_balance(self):
        presentation = Unit.objects.get(code="L")
        recipe = Recipe.objects.create(organization=self.org, code="receta-stock-test", name="Receta ficticia")
        RecipeIngredient.objects.create(
            recipe=recipe, raw_material=self.material, quantity=Decimal("0.700000"), unit=presentation,
        )
        self.make_movement(quantity=Decimal("1000.000000"))
        before = (InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.material))
        self.client.force_login(self.user)
        detail = self.client.get(reverse("recipes:recipe_detail", args=[recipe.pk]))
        self.assertEqual(detail.status_code, 200)
        response = self.client.post(reverse("recipes:recipe_update", args=[recipe.pk]), {
            "code": recipe.code, "name": "Receta ficticia editada",
        })
        self.assertEqual(response.status_code, 302)
        after = (InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.material))
        self.assertEqual(after, before)
