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

    def insert_request_pair(self, **fields):
        """Fixture al nivel de persistencia con el evento real de la primera versión."""
        from django.db import models
        source = self.sources[0]
        values = dict(organization=self.org, material=self.material, presentation=self.pack,
                      base_unit_id="ml", package_unit=self.pack.package_unit, presentation_code=self.pack.code,
                      presentation_name=self.pack.name, package_quantity=self.pack.package_quantity,
                      base_quantity_per_package=Decimal("500"), suggested_quantity=Decimal("20"),
                      origin_at=source.preparation.occurred_at, authorship="system", created_by=None)
        request = ReplenishmentRequest(**(values | fields))
        models.Model.save(request, force_insert=True)
        event = RequestEvent(request=request, version=1, kind=RequestEvent.Kind.CREATED, authorship=request.authorship,
                             actor=request.created_by, occurred_at=request.created_at, consumption=source,
                             new_quantity=request.suggested_quantity, new_status=request.status)
        models.Model.save(event, force_insert=True)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
            cursor.execute("SET CONSTRAINTS ALL DEFERRED")
        return request

    def test_presentation_integrity_before_and_after_migration(self):
        from django.db.migrations.executor import MigrationExecutor
        material = RawMaterial.objects.create(organization=self.org, code="uva", name="Zumo de uva", base_unit_id="ml")
        pack = CommercialPresentation.objects.create(material=material, code="jarra", name="Jarra de uva",
                                                     package_unit_id="L", package_quantity=Decimal("0.5"))
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        MigrationExecutor(connection).migrate([("replenishment", "0002_request_audit")])
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET CONSTRAINTS ALL DEFERRED")
            request = self.insert_request_pair(presentation=pack, presentation_name=pack.name)
            self.assertEqual(request.events.count(), 1)
            transaction.set_rollback(True)
        MigrationExecutor(connection).migrate([("replenishment", "0003_catalog_identity")])
        with self.assertRaises(IntegrityError) as error, transaction.atomic():
            self.insert_request_pair(presentation=pack, presentation_name=pack.name)
        self.assertEqual(error.exception.__cause__.diag.constraint_name, "request_presentation_identity")

    def test_material_organization_and_unit_identity(self):
        for fields in ({"organization": self.other}, {"base_unit_id": "g"}):
            with self.subTest(fields=fields), self.assertRaises(IntegrityError) as error, transaction.atomic():
                self.insert_request_pair(**fields)
            self.assertEqual(error.exception.__cause__.diag.constraint_name, "request_material_identity")
        self.assertFalse(RequestEvent.objects.exists())

    def test_system_authorship_creation_and_quantity(self):
        from django.db import models
        from django.utils import timezone
        request = self.insert_request_pair()
        request.version = 2
        old_quantity = request.suggested_quantity
        request.suggested_quantity = Decimal("25")
        models.Model.save(request, update_fields=["version", "suggested_quantity"])
        event = RequestEvent(request=request, version=2, kind=RequestEvent.Kind.QUANTITY, authorship="system",
                             actor=None, occurred_at=timezone.now(), consumption=self.sources[1],
                             previous_quantity=old_quantity, new_quantity=request.suggested_quantity,
                             previous_status=request.status, new_status=request.status)
        with self.assertRaises(IntegrityError), transaction.atomic():
            event.actor = self.bartender
            models.Model.save(event, force_insert=True)
        event.actor = None
        models.Model.save(event, force_insert=True)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        self.assertEqual(list(request.events.values_list("authorship", "actor_id")), [("system", None)] * 2)
        self.assertEqual(event.consumption.preparation.actor, self.bartender)
        with self.assertRaises(PermissionDenied):
            review_request(organization_id=self.org.pk, request_id=request.pk, status=Status.APPROVED,
                           actor=self.bartender)
