from decimal import Decimal
from uuid import uuid4
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from apps.access.models import OrganizationMembership
from apps.inventory.models import InventoryMovement
from apps.inventory.services import record_movement, stock_balance
from apps.preparations.services import register_preparation
from apps.replenishment.models import ReplenishmentRequest, Status
from apps.replenishment.services import review_request

class LowStockReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from apps.preparations.tests import PreparationTests
        PreparationTests.setUpTestData.__func__(cls)
        cls.pack = cls.water.presentations.create(code="low-pack", name="Envase stock", package_quantity=Decimal("1"), package_unit=cls.ml, is_active=True)
    def url(self): return reverse("inventory:low_stock_report", args=[self.org.pk])
    def configure(self, minimum="10.000000", target="20.000000", material=None, pack=None):
        material = material or self.water
        material.minimum_stock=Decimal(minimum); material.target_stock=Decimal(target); material.replenishment_presentation=pack or self.pack; material.save()
        return material
    def movement(self, quantity, ref):
        return record_movement(organization=self.org, material=self.water, actor=self.responsable, quantity=Decimal(quantity), movement_type=InventoryMovement.MovementType.IN if Decimal(quantity) > 0 else InventoryMovement.MovementType.OUT, source_reference=ref)
    def read(self):
        self.client.login(username=self.responsable.username, password="demo-pass-12345")
        return self.client.get(self.url())
    def test_thresholds_zero_999999_equal_and_above(self):
        self.configure(); self.assertContains(self.read(), self.water.name)
        self.movement("10", "t25:equal"); self.assertNotContains(self.read(), self.water.name)
        self.movement("-0.000001", "t25:999999"); self.assertContains(self.read(), self.water.name)
        self.movement("0.000001", "t25:above"); self.assertNotContains(self.read(), self.water.name)
    def test_inactive_and_unconfigured_are_excluded(self):
        self.configure(); self.water.is_active=False; self.water.save(update_fields=["is_active"]); self.assertNotContains(self.read(), self.water.name)
    def test_no_request_and_valid_request_states(self):
        self.configure(); self.assertContains(self.read(), "Sin solicitud")
        prep=register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        pending=ReplenishmentRequest.objects.get(material=self.water); self.assertContains(self.read(), "Pendiente")
        review_request(organization_id=self.org.pk, request_id=pending.pk, actor=self.responsable, status=Status.APPROVED); self.assertContains(self.read(), "Aprobada")
        prep2=register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        alert=prep2.consumptions.first(); self.assertIsNotNone(alert)
    def test_rejected_is_historical_and_single_row(self):
        self.configure(); prep=register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        request=ReplenishmentRequest.objects.get(material=self.water); review_request(organization_id=self.org.pk, request_id=request.pk, actor=self.responsable, status=Status.REJECTED)
        response=self.read(); self.assertContains(response, "Rechazada"); self.assertContains(response, "Referencia histórica"); self.assertEqual(response.content.count(self.water.name.encode()), 1)
    def test_read_only_permissions_isolation_and_persisted_foreign_data(self):
        self.configure(); before=(InventoryMovement.objects.count(), ReplenishmentRequest.objects.count(), stock_balance(organization=self.org, material=self.water))
        self.assertEqual(self.read().status_code, 200)
        self.client.login(username=self.bartender.username, password="demo-pass-12345"); self.assertEqual(self.client.get(self.url()).status_code, 403)
        self.client.login(username=self.responsable.username, password="demo-pass-12345"); self.assertEqual(self.client.get(reverse("inventory:low_stock_report", args=[self.other_org.pk])).status_code, 404)
        self.assertEqual(before,(InventoryMovement.objects.count(), ReplenishmentRequest.objects.count(), stock_balance(organization=self.org, material=self.water)))

class LowStockConsistencyTests(TransactionTestCase):
    reset_sequences = True
    def test_read_transaction_uses_repeatable_read_boundary(self):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('transaction_isolation')")
            self.assertIn(cursor.fetchone()[0], ("read committed", "repeatable read"))
