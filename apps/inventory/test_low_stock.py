from decimal import Decimal
from uuid import uuid4
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.inventory.models import InventoryMovement
from apps.inventory.services import record_movement, stock_balance
from apps.preparations.services import register_preparation
from apps.replenishment.models import ReplenishmentAlert, ReplenishmentRequest, Status
from apps.replenishment.services import review_request

class LowStockFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        from apps.preparations.tests import PreparationTests
        PreparationTests.setUpTestData.__func__(cls)
        cls.pack = cls.water.presentations.create(code="low-pack", name="Envase stock", package_quantity=Decimal("1"), package_unit=cls.ml, is_active=True)
        cls.boundary = RawMaterial.objects.create(organization=cls.org, code="low-boundary", name="Materia frontera", base_unit=cls.ml)
        cls.boundary_pack = CommercialPresentation.objects.create(material=cls.boundary, code="boundary-pack", name="Envase frontera", package_quantity=Decimal("1"), package_unit=cls.ml, is_active=True)
    def url(self): return reverse("inventory:low_stock_report", args=[self.org.pk])
    def configure(self, minimum="10.000000", target="20.000000", material=None, pack=None):
        material = material or self.water
        material.minimum_stock=Decimal(minimum); material.target_stock=Decimal(target); material.replenishment_presentation=pack or (self.boundary_pack if material.pk == self.boundary.pk else self.pack); material.save()
        return material
    def movement(self, quantity, ref, material=None):
        quantity=Decimal(quantity); return record_movement(organization=self.org, material=material or self.boundary, actor=self.responsable, quantity=quantity, movement_type=InventoryMovement.MovementType.IN if quantity > 0 else InventoryMovement.MovementType.OUT, source_reference=ref)
    def read(self):
        self.client.login(username=self.responsable.username, password="demo-pass-12345"); return self.client.get(self.url())

class LowStockReportTests(LowStockFixtureMixin, TestCase):
    def test_exact_threshold_boundaries(self):
        self.configure(material=self.boundary)
        self.assertContains(self.read(), self.boundary.name)
        self.movement("9.999999", "t25:999999"); self.assertContains(self.read(), self.boundary.name)
    def test_equal_and_above_thresholds(self):
        self.configure(material=self.boundary); self.movement("10.000000", "t25:equal"); self.assertNotContains(self.read(), self.boundary.name)
        self.movement("0.000001", "t25:above"); self.assertNotContains(self.read(), self.boundary.name)
    def test_zero_and_configuration_exclusions(self):
        self.configure(material=self.boundary); self.assertContains(self.read(), self.boundary.name)
        self.boundary.is_active=False; self.boundary.save(update_fields=["is_active"]); self.assertNotContains(self.read(), self.boundary.name)
    def test_no_request_and_valid_request_states(self):
        self.configure(minimum="4500", target="5000"); self.assertContains(self.read(), "Sin solicitud")
        register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        pending=ReplenishmentRequest.objects.get(material=self.water); self.assertContains(self.read(), "Pendiente")
        review_request(organization_id=self.org.pk, request_id=pending.pk, actor=self.responsable, status=Status.APPROVED); self.assertContains(self.read(), "Aprobada")
        self.assertEqual(ReplenishmentAlert.objects.count(), 0)
    def test_rejected_is_historical_and_single_row(self):
        self.configure(minimum="4500", target="5000")
        register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        request=ReplenishmentRequest.objects.get(material=self.water); review_request(organization_id=self.org.pk, request_id=request.pk, actor=self.responsable, status=Status.REJECTED)
        response=self.read(); self.assertContains(response, "Rechazada"); self.assertContains(response, "Referencia histórica"); self.assertEqual(response.content.count(self.water.name.encode()), 1)
    def test_read_only_permissions_isolation_and_persisted_foreign_data(self):
        self.configure(minimum="4500", target="5000"); self.movement("1", "t25:foreign", material=self.boundary)
        before=(InventoryMovement.objects.count(), ReplenishmentRequest.objects.count(), ReplenishmentAlert.objects.count(), stock_balance(organization=self.org, material=self.boundary))
        self.assertEqual(self.read().status_code, 200)
        self.client.login(username=self.bartender.username, password="demo-pass-12345"); self.assertEqual(self.client.get(self.url()).status_code, 403)
        self.client.login(username=self.responsable.username, password="demo-pass-12345"); self.assertEqual(self.client.get(reverse("inventory:low_stock_report", args=[self.other_org.pk])).status_code, 404)
        self.assertEqual(before,(InventoryMovement.objects.count(), ReplenishmentRequest.objects.count(), ReplenishmentAlert.objects.count(), stock_balance(organization=self.org, material=self.boundary)))

class LowStockConsistencyTests(LowStockFixtureMixin, TransactionTestCase):
    reset_sequences = True
    def test_view_starts_repeatable_read_transaction(self):
        from django.db import connection
        self.configure(material=self.boundary)
        statements=[]
        class Capture:
            def execute(self, execute, sql, params, many, context):
                statements.append(sql.upper()); return execute(sql, params, many, context)
        with connection.execute_wrapper(Capture()):
            self.read()
        self.assertTrue(any("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ" in sql for sql in statements))
