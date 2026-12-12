from decimal import Decimal
import uuid
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase
from django.db import DatabaseError, connection, transaction
from django.urls import reverse
from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.inventory.models import InventoryMovement
from apps.inventory.services import record_movement, stock_balance
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.models import Unit
from .models import Preparation, PreparationConsumption, PreparationRequest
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
        return register_preparation(
            organization=self.org, recipe_id=self.recipe.pk, produced_quantity=quantity,
            actor=self.bartender, idempotency_key=uuid.uuid4(),
        )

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

    def test_replaying_same_request_returns_same_preparation_without_second_deduction(self):
        key = uuid.uuid4()
        first = register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1,
                                     actor=self.bartender, idempotency_key=key)
        before = (Preparation.objects.count(), PreparationConsumption.objects.count(),
                  InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.water))
        replay = register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1,
                                      actor=self.bartender, idempotency_key=key)
        after = (Preparation.objects.count(), PreparationConsumption.objects.count(),
                 InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.water))
        self.assertEqual(replay.pk, first.pk)
        self.assertEqual(after, before)

    def test_reusing_request_key_with_different_data_is_rejected(self):
        key = uuid.uuid4()
        first = register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1,
                                     actor=self.bartender, idempotency_key=key)
        before = (Preparation.objects.count(), PreparationConsumption.objects.count(),
                  InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.water))
        with self.assertRaises(ValidationError):
            register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=2,
                                 actor=self.bartender, idempotency_key=key)
        self.assertTrue(Preparation.objects.filter(pk=first.pk).exists())
        after = (Preparation.objects.count(), PreparationConsumption.objects.count(),
                 InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.water))
        self.assertEqual(after, before)

    def _single_material_setup(self, *, code, quantity, stock):
        material = RawMaterial.objects.create(organization=self.org, code=code, name=f"{code} ficticia", base_unit=self.ml)
        recipe = Recipe.objects.create(organization=self.org, code=f"r-{code}", name=f"Receta {code}")
        RecipeIngredient.objects.create(recipe=recipe, raw_material=material, quantity=Decimal(quantity), unit=self.ml)
        InventoryMovement.objects.create(organization=self.org, raw_material=material, quantity=Decimal(stock), unit=self.ml,
                                         movement_type=InventoryMovement.MovementType.INITIAL, actor=self.responsable,
                                         actor_label=self.responsable.username, source_reference=f"prep-test:{code}:stock")
        return material, recipe

    def test_insufficient_stock_for_single_ingredient_is_rejected_without_writes(self):
        material, recipe = self._single_material_setup(code="short-one", quantity="50", stock="49")
        before = (Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count())
        with self.assertRaises(ValidationError):
            register_preparation(organization=self.org, recipe_id=recipe.pk, produced_quantity=1,
                                 actor=self.bartender, idempotency_key=uuid.uuid4())
        self.assertEqual((Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count()), before)
        self.assertEqual(stock_balance(organization=self.org, material=material), Decimal("49.000000"))

    def test_insufficient_stock_for_one_of_many_ingredients_rolls_back_all(self):
        first, _ = self._single_material_setup(code="enough-a", quantity="20", stock="20")
        second = RawMaterial.objects.create(organization=self.org, code="short-b", name="Materia short-b", base_unit=self.ml)
        recipe = Recipe.objects.create(organization=self.org, code="r-multi-short", name="Receta multi ficticia")
        RecipeIngredient.objects.create(recipe=recipe, raw_material=first, quantity=Decimal("20"), unit=self.ml)
        RecipeIngredient.objects.create(recipe=recipe, raw_material=second, quantity=Decimal("30"), unit=self.ml)
        InventoryMovement.objects.create(organization=self.org, raw_material=second, quantity=Decimal("29"), unit=self.ml,
                                         movement_type=InventoryMovement.MovementType.INITIAL, actor=self.responsable,
                                         actor_label=self.responsable.username, source_reference="prep-test:multi-short-b")
        before = (Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count())
        with self.assertRaises(ValidationError):
            register_preparation(organization=self.org, recipe_id=recipe.pk, produced_quantity=1,
                                 actor=self.bartender, idempotency_key=uuid.uuid4())
        self.assertEqual((Preparation.objects.count(), PreparationConsumption.objects.count(), InventoryMovement.objects.count()), before)
        self.assertEqual(stock_balance(organization=self.org, material=first), Decimal("20.000000"))
        self.assertEqual(stock_balance(organization=self.org, material=second), Decimal("29.000000"))

    def test_exact_available_stock_can_be_consumed_without_decimal_drift(self):
        material, recipe = self._single_material_setup(code="decimal-stock", quantity="0.100000", stock="0.300000")
        for _ in range(3):
            register_preparation(organization=self.org, recipe_id=recipe.pk, produced_quantity=1,
                                 actor=self.bartender, idempotency_key=uuid.uuid4())
        self.assertEqual(stock_balance(organization=self.org, material=material), Decimal("0.000000"))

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
            register_preparation(organization=self.other_org, recipe_id=self.recipe.pk, produced_quantity=1, actor=self.foreign_bartender, idempotency_key=uuid.uuid4())
        with self.assertRaises(PermissionDenied):
            register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1, actor=self.responsable, idempotency_key=uuid.uuid4())
        with self.assertRaises(PermissionDenied):
            register_preparation(organization=self.org, recipe_id=self.recipe.pk, produced_quantity=1, actor=self.foreign_bartender, idempotency_key=uuid.uuid4())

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
        response = self.client.post(reverse("preparations:create"), {
            "recipe": self.recipe.pk, "produced_quantity": 1, "idempotency_key": uuid.uuid4(),
        })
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
        InventoryMovement.objects.create(organization=self.other_org, raw_material=self.foreign_material,
                                         quantity=Decimal("20.000000"), unit=self.ml,
                                         movement_type=InventoryMovement.MovementType.INITIAL,
                                         actor=None, actor_label="seed ficticio",
                                         source_reference="t14-initial:prep-test-foreign-material-stock:v1")
        foreign = register_preparation(organization=self.other_org, recipe_id=foreign_recipe.pk,
                                       produced_quantity=1, actor=self.foreign_bartender, idempotency_key=uuid.uuid4())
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

    def test_seed_i2_demo_is_idempotent_and_does_not_change_stock(self):
        from apps.catalog.models import RawMaterial

        for code, name in (
            ("muestra-concentrado", "Concentrado ficticio de muestra"),
            ("muestra-esencia", "Esencia ficticia de muestra"),
        ):
            RawMaterial.objects.create(
                organization=self.org, code=code, name=name, base_unit=self.ml,
            )
        # El seed de catálogo también actualiza etiquetas heredadas sin crear
        # nuevas materias primas ni presentaciones duplicadas.
        call_command("seed_i1_catalog", verbosity=0)
        material_ids = dict(RawMaterial.objects.filter(organization=self.org).values_list("code", "pk"))
        call_command("seed_i2_initial_stock", verbosity=0)
        history_before = list(InventoryMovement.objects.filter(organization=self.org).order_by("pk").values_list(
            "pk", "raw_material_id", "quantity", "unit_id", "movement_type", "source_reference", "actor_label",
        ))
        demo_materials = list(RawMaterial.objects.filter(
            organization=self.org, code__in=("muestra-concentrado", "muestra-esencia"),
        ).order_by("code"))
        demo_balances_before = {
            material.code: stock_balance(organization=self.org, material=material)
            for material in demo_materials
        }
        before = (InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.water))
        call_command("seed_i2_demo", verbosity=0)
        recipe = Recipe.objects.get(organization=self.org, code="demo-cocktail-i2")
        recipe_id = recipe.pk
        ingredient_ids = set(recipe.ingredients.values_list("pk", flat=True))
        recipe.name = "Cóctel académico ficticio"
        recipe.save(update_fields=["name"])
        # Volver a etiquetas heredadas comprueba la actualización in situ en
        # una base ya utilizada; las claves y referencias de inventario no cambian.
        RawMaterial.objects.filter(organization=self.org, code="muestra-concentrado").update(
            name="Concentrado ficticio de muestra"
        )
        RawMaterial.objects.filter(organization=self.org, code="muestra-esencia").update(
            name="Esencia ficticia de muestra"
        )
        call_command("seed_i1_catalog", verbosity=0)
        call_command("seed_i2_demo", verbosity=0)
        recipe.refresh_from_db()
        self.assertEqual(recipe.pk, recipe_id)
        self.assertEqual(recipe.name, "Cóctel de la casa")
        self.assertEqual(set(recipe.ingredients.values_list("pk", flat=True)), ingredient_ids)
        self.assertEqual(
            dict(RawMaterial.objects.filter(organization=self.org).values_list("code", "pk")),
            material_ids,
        )
        first_ingredients = list(recipe.ingredients.order_by("raw_material__code").values_list(
            "raw_material__code", "quantity", "unit_id", "is_active",
        ))
        call_command("seed_i2_demo", verbosity=0)
        recipe.refresh_from_db()
        self.assertEqual(recipe.name, "Cóctel de la casa")
        self.assertEqual(recipe.ingredients.count(), 2)
        self.assertEqual(list(recipe.ingredients.order_by("raw_material__code").values_list(
            "raw_material__code", "quantity", "unit_id", "is_active",
        )), first_ingredients)
        self.assertEqual(
            (InventoryMovement.objects.count(), stock_balance(organization=self.org, material=self.water)),
            before,
        )
        self.assertEqual(
            list(InventoryMovement.objects.filter(organization=self.org).order_by("pk").values_list(
                "pk", "raw_material_id", "quantity", "unit_id", "movement_type", "source_reference", "actor_label",
            )),
            history_before,
        )
        demo_materials_after = list(RawMaterial.objects.filter(
            organization=self.org, code__in=("muestra-concentrado", "muestra-esencia"),
        ).order_by("code"))
        self.assertEqual(
            {material.code: stock_balance(organization=self.org, material=material) for material in demo_materials_after},
            demo_balances_before,
        )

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


class PreparationConcurrencyTests(TransactionTestCase):
    """Real PostgreSQL connections exercise idempotency and stock row locks."""

    reset_sequences = False

    def setUp(self):
        self.org = Organization.objects.create(code="i2-concurrency", display_name="Organización concurrente ficticia")
        self.ml, _ = Unit.objects.get_or_create(
            code="ml", defaults={"name": "Mililitro", "dimension": "volume",
                                 "factor_to_base": Decimal("1"), "is_base": True},
        )
        User = get_user_model()
        self.bartender = User.objects.create_user(username="i2-race-bartender", password="not-a-real-secret")
        self.responsable = User.objects.create_user(username="i2-race-responsable", password="not-a-real-secret")
        OrganizationMembership.objects.create(organization=self.org, user=self.bartender,
                                              profile=OrganizationMembership.Profile.BARTENDER)
        OrganizationMembership.objects.create(organization=self.org, user=self.responsable,
                                              profile=OrganizationMembership.Profile.RESPONSABLE)
        self.material = RawMaterial.objects.create(organization=self.org, code="race-material",
                                                   name="Materia concurrente ficticia", base_unit=self.ml)
        self.recipe = Recipe.objects.create(organization=self.org, code="race-recipe", name="Receta concurrente ficticia")
        RecipeIngredient.objects.create(recipe=self.recipe, raw_material=self.material,
                                        quantity=Decimal("50.000000"), unit=self.ml)
        InventoryMovement.objects.create(organization=self.org, raw_material=self.material,
                                         quantity=Decimal("50.000000"), unit=self.ml,
                                         movement_type=InventoryMovement.MovementType.INITIAL,
                                         actor=self.responsable, actor_label=self.responsable.username,
                                         source_reference="prep-test:race-stock")

    def _fixture_teardown(self):
        from django.db import connection
        if not connection.settings_dict["NAME"].startswith("test_"):
            raise RuntimeError("La limpieza transaccional solo puede ejecutarse en una base test_*.")
        tables = (
            ("replenishment_replenishmentrequest", "request_no_truncate"),
            ("replenishment_requestevent", "event_no_truncate"),
            ("inventory_inventorymovement", "inventory_movement_immutable", "inventory_movement_no_truncate"),
            ("preparations_preparation", "preparation_immutable", "preparation_no_truncate"),
            ("preparations_preparationconsumption", "preparation_consumption_immutable", "preparation_consumption_no_truncate"),
        )
        try:
            with connection.cursor() as cursor:
                for table, *triggers in tables:
                    for trigger in triggers:
                        cursor.execute(f'ALTER TABLE {table} DISABLE TRIGGER {trigger}')
            super()._fixture_teardown()
        finally:
            with connection.cursor() as cursor:
                for table, *triggers in tables:
                    for trigger in triggers:
                        cursor.execute(f'ALTER TABLE {table} ENABLE TRIGGER {trigger}')

    def _run_two_requests(self, keys, quantities=(1, 1), recipe_ids=None):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections, connection

        barrier = Barrier(2)
        recipe_ids = recipe_ids or (self.recipe.pk, self.recipe.pk)

        def submit(key, quantity, recipe_id):
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pid = cursor.fetchone()[0]
                barrier.wait(timeout=15)
                org = Organization.objects.get(pk=self.org.pk)
                actor = get_user_model().objects.get(pk=self.bartender.pk)
                try:
                    prep = register_preparation(organization=org, recipe_id=recipe_id,
                                                produced_quantity=quantity, actor=actor,
                                                idempotency_key=key)
                    return ("ok", str(prep.pk), backend_pid, "")
                except ValidationError as exc:
                    return ("rejected", None, backend_pid, "; ".join(exc.messages))
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda args: submit(*args), zip(keys, quantities, recipe_ids)))
        self.assertEqual(len({result[2] for result in results}), 2, "Las operaciones deben usar conexiones PostgreSQL independientes.")
        return results

    def test_simultaneous_replay_with_same_key_creates_one_preparation(self):
        key = str(uuid.uuid4())
        results = self._run_two_requests([key, key])
        self.assertEqual([result[0] for result in results], ["ok", "ok"])
        self.assertEqual(results[0][1], results[1][1])
        self.assertEqual(Preparation.objects.count(), 1)
        self.assertEqual(PreparationConsumption.objects.count(), 1)
        self.assertEqual(InventoryMovement.objects.filter(movement_type=InventoryMovement.MovementType.CONSUMPTION).count(), 1)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("0.000000"))

    def test_pt_i2_11_only_one_distinct_request_consumes_the_last_50_ml(self):
        results = self._run_two_requests([str(uuid.uuid4()), str(uuid.uuid4())])
        self.assertEqual(sorted(result[0] for result in results), ["ok", "rejected"])
        rejection = next(result[3] for result in results if result[0] == "rejected")
        self.assertIn("Existencias insuficientes", rejection)
        self.assertEqual(Preparation.objects.count(), 1)
        self.assertEqual(PreparationConsumption.objects.count(), 1)
        self.assertEqual(InventoryMovement.objects.filter(movement_type=InventoryMovement.MovementType.CONSUMPTION).count(), 1)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("0.000000"))

    def test_pt_i2_11_shared_material_serializes_two_different_recipes(self):
        shared = RawMaterial.objects.create(
            organization=self.org, code="race-shared-material",
            name="Materia compartida ficticia", base_unit=self.ml,
        )
        first_recipe = Recipe.objects.create(
            organization=self.org, code="race-recipe-a", name="Receta concurrente A",
        )
        second_recipe = Recipe.objects.create(
            organization=self.org, code="race-recipe-b", name="Receta concurrente B",
        )
        RecipeIngredient.objects.create(
            recipe=first_recipe, raw_material=shared,
            quantity=Decimal("500.000000"), unit=self.ml,
        )
        RecipeIngredient.objects.create(
            recipe=second_recipe, raw_material=shared,
            quantity=Decimal("500.000000"), unit=self.ml,
        )
        InventoryMovement.objects.create(
            organization=self.org, raw_material=shared, quantity=Decimal("500.000000"),
            unit=self.ml, movement_type=InventoryMovement.MovementType.INITIAL,
            actor=self.responsable, actor_label=self.responsable.username,
            source_reference="prep-test:race-shared-material-stock",
        )

        results = self._run_two_requests(
            [str(uuid.uuid4()), str(uuid.uuid4())],
            recipe_ids=(first_recipe.pk, second_recipe.pk),
        )

        self.assertEqual(sorted(result[0] for result in results), ["ok", "rejected"])
        rejection = next(result[3] for result in results if result[0] == "rejected")
        self.assertIn("Existencias insuficientes", rejection)
        self.assertEqual(Preparation.objects.filter(recipe__in=(first_recipe, second_recipe)).count(), 1)
        self.assertEqual(PreparationConsumption.objects.filter(material=shared).count(), 1)
        self.assertEqual(PreparationRequest.objects.filter(organization=self.org).count(), 1)
        self.assertEqual(
            InventoryMovement.objects.filter(
                raw_material=shared,
                movement_type=InventoryMovement.MovementType.CONSUMPTION,
            ).count(),
            1,
        )
        self.assertEqual(stock_balance(organization=self.org, material=shared), Decimal("0.000000"))

    def test_concurrent_pending_replenishment_unique_index(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import IntegrityError, connections
        from apps.catalog.models import CommercialPresentation
        from apps.replenishment.models import ReplenishmentRequest
        from apps.replenishment.services import create_request

        pack = CommercialPresentation.objects.create(material=self.material, name="Jarra de agua", code="jarra",
                                                     package_unit=self.ml, package_quantity=Decimal("500"))
        source = register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk,
                                      produced_quantity=1, idempotency_key=uuid.uuid4()).consumptions.get()
        barrier = Barrier(2)

        def submit():
            db = connections["default"]
            try:
                with db.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                barrier.wait(timeout=15)
                try:
                    create_request(organization_id=self.org.pk, material_id=self.material.pk,
                                   presentation_id=pack.pk, consumption_id=source.pk, actor=self.responsable,
                                   quantity=Decimal("10"))
                except IntegrityError as error:
                    return pid, error.__cause__.diag.constraint_name
                return pid, "created"
            finally:
                db.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit) for _ in range(2)]
            results = [future.result(timeout=30) for future in futures]
        self.assertEqual(len({pid for pid, outcome in results}), 2)
        self.assertCountEqual([outcome for pid, outcome in results], ["created", "one_pending_request_per_material"])
        self.assertEqual(ReplenishmentRequest.objects.get().events.count(), 1)

    def test_concurrent_recipes_recalculate_one_pending_request(self):
        from apps.catalog.models import CommercialPresentation
        from apps.replenishment.models import ReplenishmentRequest
        pack = CommercialPresentation.objects.create(material=self.material, name="Botella de agua", code="botella",
                                                     package_unit=self.ml, package_quantity=Decimal("10"))
        self.material.minimum_stock = Decimal("70")
        self.material.target_stock = Decimal("100")
        self.material.replenishment_presentation = pack
        self.material.save()
        InventoryMovement.objects.create(organization=self.org, raw_material=self.material, unit=self.ml,
                                         quantity=Decimal("50"), movement_type="initial", actor=self.responsable,
                                         actor_label="Carga de agua", source_reference="t22:concurrencia")
        other = Recipe.objects.create(organization=self.org, code="agua", name="Agua fresca")
        RecipeIngredient.objects.create(recipe=other, raw_material=self.material, unit=self.ml, quantity=Decimal("50"))
        results = self._run_two_requests([uuid.uuid4(), uuid.uuid4()], recipe_ids=[self.recipe.pk, other.pk])
        self.assertEqual([result[0] for result in results], ["ok", "ok"])
        request = ReplenishmentRequest.objects.get()
        self.assertEqual(request.suggested_quantity, Decimal("100"))
        self.assertEqual(list(request.events.values_list("new_quantity", flat=True)), [Decimal("50"), Decimal("100")])
