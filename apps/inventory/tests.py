from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, transaction
from django.db.models import Sum
from django.db.models import QuerySet
from django.test import TestCase, TransactionTestCase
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
        # Reproduce un estado histórico ajeno al gestor público del catálogo.
        QuerySet(model=RawMaterial).filter(pk=material.pk).update(organization=self.other_org)
        with self.assertRaises(ValidationError):
            stock_balance(organization=self.org, material=material)

    def test_base_unit_cannot_change_after_inventory_exists_and_original_balance_is_preserved(self):
        movement = self.make_movement(quantity=Decimal("2000.000000"))
        material = RawMaterial.objects.get(pk=self.material.pk)
        material.base_unit = self.gram
        with self.assertRaises(ValidationError) as raised:
            material.save()
        self.assertIn("base_unit", raised.exception.message_dict)
        material.refresh_from_db()
        movement.refresh_from_db()
        self.assertEqual(material.base_unit_id, "ml")
        self.assertEqual(movement.unit_id, "ml")
        self.assertEqual(movement.quantity, Decimal("2000.000000"))
        self.assertEqual(stock_balance(organization=self.org, material=material), Decimal("2000.000000"))

    def test_balance_refuses_legacy_movement_with_incompatible_unit_without_combining_values(self):
        self.make_movement(quantity=Decimal("2000.000000"), source_reference="test:valid:2000")
        # Simulate a legacy/corrupt row written outside the validated model path.
        # It is an INSERT, so the immutable-history triggers correctly allow it;
        # stock_balance must fail closed instead of adding grams to milliliters.
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO inventory_inventorymovement "
                "(organization_id, raw_material_id, quantity, unit_id, movement_type, occurred_at, "
                "actor_id, actor_label, source_reference) "
                "VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP, %s, %s, %s)",
                [self.org.pk, self.material.pk, Decimal("10.000000"), self.gram.pk,
                 InventoryMovement.MovementType.IN, self.user.pk, self.user.username,
                 "test:legacy:wrong-dimension"],
            )
        self.assertEqual(InventoryMovement.objects.filter(raw_material=self.material).count(), 2)
        with self.assertRaisesMessage(ValidationError, "no se puede calcular un saldo dimensionalmente consistente"):
            stock_balance(organization=self.org, material=self.material)
        self.assertEqual(
            InventoryMovement.objects.filter(raw_material=self.material, unit=self.ml)
            .aggregate(total=Sum("quantity"))["total"],
            Decimal("2000.000000"),
        )

    def test_immutable_triggers_allow_atomic_multi_movement_insert_and_rollback(self):
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.make_movement(source_reference="test:preparation:one:line:a")
                self.make_movement(
                    raw_material=self.second_material,
                    source_reference="test:preparation:one:line:b",
                )
                raise RuntimeError("rollback de prueba")
        self.assertEqual(InventoryMovement.objects.count(), 0)
        with transaction.atomic():
            self.make_movement(source_reference="test:preparation:two:line:a")
            self.make_movement(
                raw_material=self.second_material,
                source_reference="test:preparation:two:line:b",
            )
        self.assertEqual(InventoryMovement.objects.count(), 2)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("250.125000"))
        self.assertEqual(stock_balance(organization=self.org, material=self.second_material), Decimal("250.125000"))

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


class InventoryMovementTransactionTests(TransactionTestCase):
    """Exercises future multi-row writes using real commit/rollback boundaries."""

    reset_sequences = False

    def setUp(self):
        self.org = Organization.objects.create(code="transaction-stock", display_name="Organización transaccional ficticia")
        self.ml, _ = Unit.objects.get_or_create(
            code="ml",
            defaults={"name": "Mililitro", "dimension": "volume", "factor_to_base": Decimal("1"), "is_base": True},
        )
        self.material = RawMaterial.objects.create(
            organization=self.org, code="transaction-material", name="Materia transaccional ficticia", base_unit=self.ml,
        )
        self.second_material = RawMaterial.objects.create(
            organization=self.org, code="transaction-material-b", name="Segunda materia ficticia", base_unit=self.ml,
        )
        self.user = get_user_model().objects.create_user(username="transaction-responsable")
        OrganizationMembership.objects.create(
            organization=self.org, user=self.user, profile=OrganizationMembership.Profile.RESPONSABLE,
        )

    def _fixture_teardown(self):
        # Django's PostgreSQL TransactionTestCase cleanup uses TRUNCATE, which
        # correctly fires the production immutability trigger. Only the isolated
        # test database's teardown may suspend these triggers; they remain active
        # for the complete test body and are restored even if flush raises.
        from django.db import connection
        database_name = connection.settings_dict["NAME"]
        if not database_name.startswith("test_"):
            raise RuntimeError("La limpieza transaccional solo puede ejecutarse en una base test_*.")
        try:
            with connection.cursor() as cursor:
                cursor.execute("ALTER TABLE replenishment_replenishmentrequest DISABLE TRIGGER request_no_truncate")
                cursor.execute("ALTER TABLE replenishment_requestevent DISABLE TRIGGER event_no_truncate")
                cursor.execute("ALTER TABLE inventory_inventorymovement DISABLE TRIGGER inventory_movement_immutable")
                cursor.execute("ALTER TABLE inventory_inventorymovement DISABLE TRIGGER inventory_movement_no_truncate")
                cursor.execute("ALTER TABLE preparations_preparation DISABLE TRIGGER preparation_immutable")
                cursor.execute("ALTER TABLE preparations_preparation DISABLE TRIGGER preparation_no_truncate")
                cursor.execute("ALTER TABLE preparations_preparationconsumption DISABLE TRIGGER preparation_consumption_immutable")
                cursor.execute("ALTER TABLE preparations_preparationconsumption DISABLE TRIGGER preparation_consumption_no_truncate")
            super()._fixture_teardown()
        finally:
            with connection.cursor() as cursor:
                cursor.execute("ALTER TABLE replenishment_replenishmentrequest ENABLE TRIGGER request_no_truncate")
                cursor.execute("ALTER TABLE replenishment_requestevent ENABLE TRIGGER event_no_truncate")
                cursor.execute("ALTER TABLE inventory_inventorymovement ENABLE TRIGGER inventory_movement_immutable")
                cursor.execute("ALTER TABLE inventory_inventorymovement ENABLE TRIGGER inventory_movement_no_truncate")
                cursor.execute("ALTER TABLE preparations_preparation ENABLE TRIGGER preparation_immutable")
                cursor.execute("ALTER TABLE preparations_preparation ENABLE TRIGGER preparation_no_truncate")
                cursor.execute("ALTER TABLE preparations_preparationconsumption ENABLE TRIGGER preparation_consumption_immutable")
                cursor.execute("ALTER TABLE preparations_preparationconsumption ENABLE TRIGGER preparation_consumption_no_truncate")

    def test_postgres_triggers_allow_transactional_multi_line_insert_and_rollback(self):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT tgname FROM pg_trigger WHERE tgrelid = 'inventory_inventorymovement'::regclass "
                "AND NOT tgisinternal AND tgenabled = 'O' ORDER BY tgname"
            )
            self.assertEqual([row[0] for row in cursor.fetchall()], [
                "inventory_movement_immutable", "inventory_movement_no_truncate",
            ])

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                record_movement(
                    organization=self.org, material=self.material, actor=self.user,
                    quantity=Decimal("700.000000"), movement_type=InventoryMovement.MovementType.IN,
                    source_reference="prep:rollback:movement:line-a",
                )
                record_movement(
                    organization=self.org, material=self.second_material, actor=self.user,
                    quantity=Decimal("300.000000"), movement_type=InventoryMovement.MovementType.IN,
                    source_reference="prep:rollback:movement:line-b",
                )
                raise RuntimeError("fallo simulado para confirmar rollback atómico")
        self.assertEqual(InventoryMovement.objects.count(), 0)

        with transaction.atomic():
            record_movement(
                organization=self.org, material=self.material, actor=self.user,
                quantity=Decimal("700.000000"), movement_type=InventoryMovement.MovementType.IN,
                source_reference="prep:committed:movement:line-a",
            )
            record_movement(
                organization=self.org, material=self.second_material, actor=self.user,
                quantity=Decimal("300.000000"), movement_type=InventoryMovement.MovementType.IN,
                source_reference="prep:committed:movement:line-b",
            )
        self.assertEqual(InventoryMovement.objects.count(), 2)

    def test_postgres_immutability_triggers_do_not_block_concurrent_event_inserts(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections

        barrier = Barrier(2)

        def insert_event(reference, quantity):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return record_movement(
                    organization=self.org, material=self.material, actor=self.user,
                    quantity=Decimal(quantity), movement_type=InventoryMovement.MovementType.IN,
                    source_reference=reference,
                ).pk
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            ids = list(pool.map(
                lambda values: insert_event(*values),
                [("prep:parallel:movement:line-a", "10.000000"),
                 ("prep:parallel:movement:line-b", "20.000000")],
            ))
        self.assertEqual(len(set(ids)), 2)
        self.assertEqual(InventoryMovement.objects.filter(raw_material=self.material).count(), 2)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("30.000000"))
