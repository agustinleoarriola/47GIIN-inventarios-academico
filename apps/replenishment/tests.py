from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.inventory.models import InventoryMovement
from apps.preparations.services import register_preparation
from apps.recipes.models import Recipe, RecipeIngredient
from .models import ReplenishmentRequest, RequestEvent, Status
from .services import change_quantity, create_request, review_request


class RequestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="olmo", display_name="Barra del Olmo")
        cls.other = Organization.objects.create(code="pinar", display_name="Barra del Pinar")
        cls.manager = get_user_model().objects.create_user("Clara")
        cls.bartender = get_user_model().objects.create_user("Mateo")
        cls.admin = get_user_model().objects.create_user("Lidia")
        for actor, profile in [(cls.manager, "responsable_barra"), (cls.bartender, "bartender"), (cls.admin, "administracion")]:
            OrganizationMembership.objects.create(organization=cls.org, user=actor, profile=profile)
        cls.material = RawMaterial.objects.create(organization=cls.org, code="pera", name="Zumo de pera", base_unit_id="ml")
        cls.pack = CommercialPresentation.objects.create(material=cls.material, code="jarra", name="Jarra de pera",
                                                         package_unit_id="L", package_quantity=Decimal("0.5"))
        recipe = Recipe.objects.create(organization=cls.org, code="pera", name="Refresco de pera")
        RecipeIngredient.objects.create(recipe=recipe, raw_material=cls.material, unit_id="ml", quantity=Decimal("10"))
        InventoryMovement.objects.create(organization=cls.org, raw_material=cls.material, unit_id="ml",
                                         quantity=Decimal("100"), movement_type="initial", actor=cls.manager,
                                         actor_label="Clara", source_reference="t21:pera")
        cls.sources = [
            register_preparation(organization=cls.org, actor=cls.bartender, recipe_id=recipe.pk,
                                 produced_quantity=1, idempotency_key=uuid4()).consumptions.get() for _ in range(2)
        ]

    def create(self, **kwargs):
        values = dict(organization_id=self.org.pk, material_id=self.material.pk, presentation_id=self.pack.pk,
                      quantity=Decimal("20.000001"), consumption_id=self.sources[0].pk, actor=self.manager)
        return create_request(**(values | kwargs))

    def test_quantity_history_snapshot_and_review(self):
        request = self.create()
        params = dict(request_id=request.pk, organization_id=self.org.pk, actor=self.manager)
        change_quantity(**params, quantity=Decimal("30"), consumption_id=self.sources[1].pk)
        review_request(**params, status=Status.APPROVED)
        self.pack.package_quantity = Decimal("1")
        self.pack.save(update_fields=["package_quantity"])
        request.refresh_from_db()
        self.assertEqual(request.base_quantity_per_package, Decimal("500"))
        self.assertEqual(request.package_quantity, Decimal("0.5"))
        self.assertEqual(request.reviewed_by, self.manager)
        created, changed, reviewed = request.events.all()
        self.assertEqual(created.consumption.preparation.actor, self.bartender)
        self.assertEqual(created.actor, self.manager)
        self.assertEqual(changed.previous_quantity, created.new_quantity)
        self.assertEqual(changed.new_quantity, reviewed.previous_quantity)
        self.assertEqual(changed.consumption.movement, self.sources[1].movement)
        self.assertEqual(reviewed.occurred_at, request.reviewed_at)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS request_has_event IMMEDIATE")

    def test_terminal_states(self):
        for status in (Status.APPROVED, Status.REJECTED):
            request = self.create()
            params = dict(request_id=request.pk, organization_id=self.org.pk, actor=self.manager)
            with self.assertRaises(ValidationError):
                review_request(**params, status="invalid")
            review_request(**params, status=status)
            for target in Status.values:
                with self.assertRaises(ValidationError):
                    review_request(**params, status=target)
            with self.assertRaises(ValidationError):
                change_quantity(**params, quantity=Decimal("5"), consumption_id=self.sources[1].pk)
            self.assertEqual(request.events.count(), 2)

    def test_authorization_and_scope(self):
        for actor in (self.bartender, self.admin):
            with self.assertRaises(PermissionDenied):
                self.create(actor=actor)
        with self.assertRaises(PermissionDenied):
            self.create(organization_id=self.other.pk)
        foreign = RawMaterial.objects.create(organization=self.other, name="Agua", code="agua", base_unit_id="ml")
        with self.assertRaises(ValidationError):
            self.create(material_id=foreign.pk)
        OrganizationMembership.objects.filter(user=self.manager).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            self.create()

    def test_amount_validation_and_atomic_rollback(self):
        for quantity in (Decimal("0"), Decimal("-1"), Decimal("0.0000001"), 0.1):
            with self.assertRaises((IntegrityError, ValidationError)):
                self.create(quantity=quantity)
        request = self.create()
        with self.assertRaises(IntegrityError):
            change_quantity(request_id=request.pk, organization_id=self.org.pk, actor=self.manager,
                            quantity=Decimal("35"), consumption_id=self.sources[0].pk)
        request.refresh_from_db()
        self.assertEqual(request.version, 1)
        self.assertEqual(request.suggested_quantity, Decimal("20.000001"))
        self.assertEqual(request.events.count(), 1)

    def test_immutable_history_and_database_guards(self):
        request = self.create()
        event = request.events.get()
        for row in (request, event):
            with self.assertRaises(ValidationError):
                row.delete()
            with self.assertRaises(ValidationError):
                type(row).objects.filter(pk=row.pk).update(version=4)
        with self.assertRaises(ProtectedError):
            self.pack.delete()
        with connection.cursor() as cursor:
            for sql in ("DELETE FROM replenishment_requestevent WHERE id=%s",
                        "UPDATE replenishment_requestevent SET version=2 WHERE id=%s"):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    cursor.execute(sql, [event.pk])
            with self.assertRaises(IntegrityError), transaction.atomic():
                cursor.execute("UPDATE replenishment_replenishmentrequest SET version=2, suggested_quantity=99 WHERE id=%s", [request.pk])
                cursor.execute("SET CONSTRAINTS request_has_event IMMEDIATE")

    def test_consumption_cannot_cross_organization_or_material(self):
        for org in (self.org, self.other):
            manager = self.manager
            if org == self.other:
                OrganizationMembership.objects.create(organization=org, user=manager, profile="responsable_barra")
            material = RawMaterial.objects.create(organization=org, code="uva", name="Zumo de uva", base_unit_id="ml")
            pack = CommercialPresentation.objects.create(material=material, code="botella", name="Botella de uva",
                                                         package_unit_id="ml", package_quantity=Decimal("750"))
            with self.assertRaises(ValidationError):
                self.create(organization_id=org.pk, material_id=material.pk, presentation_id=pack.pk)
        self.assertFalse(RequestEvent.objects.exists())

    def test_installation_preserves_preexisting_consumption_and_configuration(self):
        from django.db.migrations.executor import MigrationExecutor
        from apps.catalog.models import Supplier
        from apps.preparations.models import PreparationConsumption

        supplier = Supplier.objects.create(organization=self.org, code="vega", name="Huerta de la Vega")
        self.pack.supplier = supplier
        self.pack.save(update_fields=["supplier"])
        self.material.minimum_stock = Decimal("5")
        self.material.target_stock = Decimal("20")
        self.material.replenishment_presentation = self.pack
        self.material.save()

        def snapshot():
            return [list(model.objects.order_by("pk").values()) for model in (
                Organization, Supplier, RawMaterial, CommercialPresentation, PreparationConsumption, InventoryMovement,
            )]

        before = snapshot()
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        executor.migrate([("replenishment", None)])
        MigrationExecutor(connection).migrate(latest)
        self.assertEqual(snapshot(), before)
        self.assertFalse(ReplenishmentRequest.objects.exists())
