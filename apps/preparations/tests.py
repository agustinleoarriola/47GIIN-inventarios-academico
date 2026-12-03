from decimal import Decimal
import uuid
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.db import DatabaseError, connection, transaction
from django.urls import reverse
from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.inventory.models import InventoryMovement
from apps.inventory.services import record_movement, stock_balance
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.models import Unit
from .models import Preparation, PreparationConsumption
from .services import register_preparation


class PreparationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="i1-demo", display_name="Organización ficticia")
        cls.other_org = Organization.objects.create(code="other-prep", display_name="Otra organización ficticia")
        cls.ml = Unit.objects.get(code="ml")
        cls.liter = Unit.objects.get(code="L")
        cls.g = Unit.objects.get(code="g")
        User = get_user_model()
        cls.bartender = User.objects.create_user(username="prep-bartender", password="demo-pass-12345")
        cls.responsable = User.objects.create_user(username="prep-responsable", password="demo-pass-12345")
        cls.foreign_bartender = User.objects.create_user(username="prep-foreign", password="demo-pass-12345")
        OrganizationMembership.objects.create(organization=cls.org, user=cls.bartender, profile=OrganizationMembership.Profile.BARTENDER)
        OrganizationMembership.objects.create(organization=cls.org, user=cls.responsable, profile=OrganizationMembership.Profile.RESPONSABLE)
        OrganizationMembership.objects.create(organization=cls.other_org, user=cls.foreign_bartender, profile=OrganizationMembership.Profile.BARTENDER)
        cls.water = RawMaterial.objects.create(organization=cls.org, code="prep-water", name="Agua ficticia", base_unit=cls.ml)
        cls.syrup = RawMaterial.objects.create(organization=cls.org, code="prep-syrup", name="Sirope ficticio", base_unit=cls.ml)
        cls.foreign_material = RawMaterial.objects.create(organization=cls.other_org, code="prep-foreign", name="Materia externa", base_unit=cls.ml)
        cls.recipe = Recipe.objects.create(organization=cls.org, code="prep-demo", name="Receta ficticia")
        cls.water_line = RecipeIngredient.objects.create(recipe=cls.recipe, raw_material=cls.water, quantity=Decimal("0.700000"), unit=cls.liter)
        cls.syrup_line = RecipeIngredient.objects.create(recipe=cls.recipe, raw_material=cls.syrup, quantity=Decimal("5.000000"), unit=cls.ml)
        InventoryMovement.objects.create(organization=cls.org, raw_material=cls.water, quantity=Decimal("5000.000000"), unit=cls.ml, movement_type=InventoryMovement.MovementType.INITIAL, actor=cls.responsable, actor_label=cls.responsable.username, source_reference="prep-test:water-stock")
        InventoryMovement.objects.create(organization=cls.org, raw_material=cls.syrup, quantity=Decimal("100.000000"), unit=cls.ml, movement_type=InventoryMovement.MovementType.INITIAL, actor=cls.responsable, actor_label=cls.responsable.username, source_reference="prep-test:syrup-stock")

    def run_prep(self, quantity=1):
        return register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=quantity, actor=self.bartender)

    def test_one_preparation_creates_exact_linked_consumption_movements(self):
        prep = self.run_prep(1)
        self.assertEqual(prep.consumptions.count(), 2)
        self.assertEqual(stock_balance(organization=self.org, material=self.water), Decimal("4300.000000"))
        self.assertEqual(stock_balance(organization=self.org, material=self.syrup), Decimal("95.000000"))
        for line in prep.consumptions.select_related("movement"):
            movement = line.movement
            self.assertEqual(movement.organization_id, prep.organization_id)
            self.assertEqual(movement.actor_id, prep.actor_id)
            self.assertEqual(movement.raw_material_id, line.material_id)
            self.assertEqual(movement.quantity, -line.consumed_quantity)
            self.assertTrue(movement.source_reference.startswith(f"prep:{prep.pk}:line:{line.pk}"))

    def test_multiple_preparations_scale_each_decimal_consumption(self):
        prep = self.run_prep(3)
        amounts = {line.material_id: line.consumed_quantity for line in prep.consumptions.all()}
        self.assertEqual(amounts[self.water.pk], Decimal("2100.000000"))
        self.assertEqual(amounts[self.syrup.pk], Decimal("15.000000"))
        self.run_prep(1)
        self.assertEqual(stock_balance(organization=self.org, material=self.water), Decimal("2200.000000"))

    def test_invalid_quantity_inactive_recipe_and_material_are_rejected(self):
        for value in (0, -1, "1.5", "bad"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                self.run_prep(value)
        self.recipe.is_active = False; self.recipe.save()
        with self.assertRaises(ValidationError): self.run_prep(1)
        self.recipe.is_active = True; self.recipe.save()
        self.water.is_active = False; self.water.save()
        before = InventoryMovement.objects.count()
        with self.assertRaises(ValidationError): self.run_prep(1)
        self.assertEqual(InventoryMovement.objects.count(), before)

    def test_other_organization_and_non_bartender_cannot_register(self):
        with self.assertRaises(ValidationError):
            register_preparation(organization=self.other_org, recipe_id=self.recipe.pk, produced_quantity=1, actor=self.foreign_bartender)
        with self.assertRaises(PermissionDenied):
            register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1, actor=self.responsable)
        with self.assertRaises(PermissionDenied):
            register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1, actor=self.foreign_bartender)

    def test_inactive_membership_and_organization_deny(self):
        OrganizationMembership.objects.filter(user=self.bartender, organization=self.org).update(is_active=False)
        with self.assertRaises(PermissionDenied): self.run_prep(1)

    def test_bartender_cannot_use_general_movement_writer(self):
        with self.assertRaises(PermissionDenied):
            record_movement(organization=self.org, material=self.water, actor=self.bartender,
                            quantity=Decimal("1.000000"),
                            movement_type=InventoryMovement.MovementType.OUT,
                            source_reference="prep:forbidden-general-writer")

    def test_consumption_snapshot_requires_linked_movement(self):
        prep = self.run_prep(1)
        snapshot = PreparationConsumption(
            preparation=prep, ingredient=self.water_line, material=self.water,
            recipe_quantity=Decimal("0.700000"), recipe_unit=self.liter,
            consumed_quantity=Decimal("700.000000"), base_unit=self.ml,
        )
        with self.assertRaises(ValidationError):
            snapshot.save()

    def test_incomplete_preparation_cannot_be_created_outside_registration_service(self):
        before = (Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count())
        candidate = Preparation(
            id=uuid.uuid4(), organization=self.org, recipe=self.recipe,
            produced_quantity=1, actor=self.bartender,
        )
        with self.assertRaises(ValidationError):
            candidate.save()
        with self.assertRaises(ValidationError):
            Preparation.objects.bulk_create([Preparation(
                id=uuid.uuid4(), organization=self.org, recipe=self.recipe,
                produced_quantity=1, actor=self.bartender,
            )])
        self.assertEqual((Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count()), before)

    def test_failure_after_first_movement_rolls_back_everything(self):
        before_preps = Preparation.objects.count()
        before_lines = PreparationConsumption.objects.count()
        before_movements = InventoryMovement.objects.count()
        from apps.preparations import services
        original = services.record_preparation_consumption
        calls = {"n": 0}
        def fail_second(**kwargs):
            calls["n"] += 1
            if calls["n"] == 2:
                raise ValidationError("fallo simulado en el segundo ingrediente")
            return original(**kwargs)
        with patch.object(services, "record_preparation_consumption", side_effect=fail_second):
            with self.assertRaises(ValidationError): self.run_prep(1)
        self.assertEqual(Preparation.objects.count(), before_preps)
        self.assertEqual(PreparationConsumption.objects.count(), before_lines)
        self.assertEqual(InventoryMovement.objects.count(), before_movements)

    def test_recipe_change_does_not_rewrite_historical_snapshot_or_movement(self):
        prep = self.run_prep(2)
        line = prep.consumptions.get(material=self.water)
        old_qty = line.consumed_quantity
        old_move = line.movement.quantity
        self.water_line.quantity = Decimal("1.000000"); self.water_line.unit = self.ml; self.water_line.save()
        line.refresh_from_db(); line.movement.refresh_from_db()
        self.assertEqual(line.consumed_quantity, old_qty)
        self.assertEqual(line.movement.quantity, old_move)
        self.assertEqual(line.recipe_quantity, Decimal("0.700000"))

    def test_http_form_authorized_for_bartender_and_read_result(self):
        self.client.force_login(self.bartender)
        response = self.client.post(reverse("preparations:create"), {"recipe": self.recipe.pk, "produced_quantity": 1})
        self.assertEqual(response.status_code, 302)
        detail = self.client.get(response.url)
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Agua ficticia")
        self.assertContains(detail, "700,000000")

    def test_http_rejects_responsable_and_foreign_records(self):
        self.client.force_login(self.responsable)
        self.assertEqual(self.client.get(reverse("preparations:create")).status_code, 403)
        self.client.force_login(self.bartender)
        foreign_recipe = Recipe.objects.create(organization=self.other_org, code="foreign-prep", name="Receta externa")
        RecipeIngredient.objects.create(recipe=foreign_recipe, raw_material=self.foreign_material,
                                        quantity=Decimal("10.000000"), unit=self.ml)
        foreign = register_preparation(organization=self.other_org, recipe_id=foreign_recipe.pk,
                                       produced_quantity=1, actor=self.foreign_bartender)
        self.assertEqual(self.client.get(reverse("preparations:detail", args=[foreign.pk])).status_code, 404)

    def test_read_only_recipe_does_not_change_movements_or_balances(self):
        before_count = InventoryMovement.objects.count()
        before_balance = stock_balance(organization=self.org, material=self.water)
        response = self.client.get(reverse("recipes:recipe_detail", args=[self.recipe.pk]))
        self.assertEqual(response.status_code, 302)  # anonymous login redirect
        self.assertEqual(InventoryMovement.objects.count(), before_count)
        self.assertEqual(stock_balance(organization=self.org, material=self.water), before_balance)

    def test_used_ingredient_can_be_retired_without_losing_history_and_is_not_reused(self):
        historic = self.run_prep(1)
        historic_line = historic.consumptions.get(material=self.water)
        self.client.force_login(self.responsable)
        response = self.client.post(reverse("recipes:ingredient_delete", args=[self.recipe.pk, self.water_line.pk]))
        self.assertEqual(response.status_code, 302)
        self.water_line.refresh_from_db()
        self.assertFalse(self.water_line.is_active)
        historic_line.refresh_from_db()
        historic_line.movement.refresh_from_db()
        self.assertEqual(historic_line.material_id, self.water.pk)
        self.assertEqual(historic_line.consumed_quantity, Decimal("700.000000"))
        self.assertEqual(historic_line.movement.quantity, Decimal("-700.000000"))
        later = self.run_prep(1)
        self.assertFalse(later.consumptions.filter(ingredient=self.water_line).exists())
        self.assertEqual(later.consumptions.count(), 1)

    def test_consumption_service_rejects_fake_preparation_and_direct_orphan_movement(self):
        from apps.inventory.services import record_preparation_consumption
        fake = Preparation(
            id=uuid.uuid4(), organization=self.org, recipe=self.recipe,
            produced_quantity=1, actor=self.bartender,
        )
        before = (Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count())
        with self.assertRaises(ValidationError):
            record_preparation_consumption(preparation=fake, ingredient=self.water_line)
        with self.assertRaises(ValidationError):
            InventoryMovement.objects.create(
                organization=self.org, raw_material=self.water, quantity=Decimal("-700.000000"),
                unit=self.ml, movement_type=InventoryMovement.MovementType.CONSUMPTION,
                actor=self.bartender, actor_label=self.bartender.username,
                source_reference=f"prep:{uuid.uuid4()}:line:{uuid.uuid4()}:ingredient:{self.water_line.pk}",
            )
        self.assertEqual((Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count()), before)

    def test_one_preparation_cannot_consume_the_same_recipe_line_twice(self):
        from apps.inventory.services import record_preparation_consumption
        prep = self.run_prep(1)
        before = (PreparationConsumption.objects.filter(preparation=prep).count(), InventoryMovement.objects.count())
        with self.assertRaises(ValidationError):
            record_preparation_consumption(preparation=prep, ingredient=self.water_line)
        self.assertEqual((PreparationConsumption.objects.filter(preparation=prep).count(), InventoryMovement.objects.count()), before)

    def test_recipe_change_cannot_add_consumption_to_a_historical_preparation(self):
        from apps.inventory.services import record_preparation_consumption
        prep = self.run_prep(2)
        new_material = RawMaterial.objects.create(
            organization=self.org, code="prep-new-material", name="Ingrediente nuevo ficticio", base_unit=self.ml,
        )
        InventoryMovement.objects.create(
            organization=self.org, raw_material=new_material, quantity=Decimal("500.000000"), unit=self.ml,
            movement_type=InventoryMovement.MovementType.INITIAL, actor=self.responsable,
            actor_label=self.responsable.username, source_reference="prep-test:new-material-stock",
        )
        new_line = RecipeIngredient.objects.create(
            recipe=self.recipe, raw_material=new_material, quantity=Decimal("20.000000"), unit=self.ml,
        )
        original_lines = list(prep.consumptions.order_by("id").values_list(
            "ingredient_id", "material_id", "consumed_quantity", "movement_id",
        ))
        before = (
            InventoryMovement.objects.count(),
            PreparationConsumption.objects.filter(preparation=prep).count(),
            stock_balance(organization=self.org, material=new_material),
        )
        with self.assertRaises(ValidationError):
            record_preparation_consumption(preparation=prep, ingredient=new_line)
        after = (
            InventoryMovement.objects.count(),
            PreparationConsumption.objects.filter(preparation=prep).count(),
            stock_balance(organization=self.org, material=new_material),
        )
        self.assertEqual(after, before)
        self.assertEqual(list(prep.consumptions.order_by("id").values_list(
            "ingredient_id", "material_id", "consumed_quantity", "movement_id",
        )), original_lines)

    def test_persisted_preparation_and_snapshot_are_immutable_in_model_and_postgresql(self):
        prep = self.run_prep(2)
        original_quantity = prep.produced_quantity
        prep.produced_quantity = 3
        with self.assertRaises(ValidationError):
            prep.save()
        prep.refresh_from_db()
        self.assertEqual(prep.produced_quantity, original_quantity)
        with self.assertRaises(ValidationError):
            prep.delete()
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                Preparation.objects.filter(pk=prep.pk).update(produced_quantity=3)
        snapshot = prep.consumptions.get(material=self.water)
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("UPDATE preparations_preparationconsumption SET consumed_quantity = 1 WHERE id = %s", [snapshot.pk])
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("DELETE FROM preparations_preparation WHERE id = %s", [prep.pk])
        with self.assertRaises(DatabaseError), transaction.atomic():
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute("TRUNCATE TABLE preparations_preparationconsumption")
        prep.refresh_from_db()
        self.assertEqual(prep.produced_quantity, 2)
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.consumed_quantity, Decimal("1400.000000"))
