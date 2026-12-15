from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.units.models import Unit
from .models import InventoryMovement
from .services import stock_balance

class MovementReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="report-org", display_name="Organización informe")
        cls.other = Organization.objects.create(code="report-other", display_name="Otra organización")
        cls.unit = Unit.objects.get(code="ml")
        cls.material = RawMaterial.objects.create(organization=cls.org, code="report-mat", name="Material informe", base_unit=cls.unit)
        cls.second = RawMaterial.objects.create(organization=cls.org, code="report-second", name="Segundo material", base_unit=cls.unit)
        cls.foreign = RawMaterial.objects.create(organization=cls.other, code="foreign-mat", name="Material externo", base_unit=cls.unit)
        User = get_user_model()
        cls.user = User.objects.create_user(username="report-user", password="x")
        cls.admin = User.objects.create_user(username="report-admin", password="x")
        cls.bartender = User.objects.create_user(username="report-bartender", password="x")
        for user, profile in ((cls.user, OrganizationMembership.Profile.RESPONSABLE), (cls.admin, OrganizationMembership.Profile.ADMINISTRACION), (cls.bartender, OrganizationMembership.Profile.BARTENDER)):
            OrganizationMembership.objects.create(organization=cls.org, user=user, profile=profile)
    def setUp(self):
        self.client.login(username="report-user", password="x")
    def movement(self, when, ref, material=None, quantity=Decimal("10.000000"), movement_type="initial"):
        return InventoryMovement.objects.create(organization=self.org, raw_material=material or self.material, quantity=quantity, unit=self.unit, movement_type=movement_type, occurred_at=when, actor=self.user, actor_label=self.user.username, source_reference=ref)
    def test_filter_material_dates_and_order_without_effects(self):
        zone = ZoneInfo("Europe/Madrid")
        first = datetime(2026, 12, 10, 0, 0, tzinfo=zone)
        last = datetime(2026, 12, 10, 23, 59, 59, tzinfo=zone)
        next_day = datetime(2026, 12, 11, 0, 0, tzinfo=zone)
        self.movement(first, "report:first", quantity=Decimal("10.000000"))
        self.movement(last, "report:last", quantity=Decimal("-2.000000"), movement_type="out")
        self.movement(next_day, "report:next")
        self.movement(last, "report:second", material=self.second)
        before = list(InventoryMovement.objects.values_list("source_reference", "quantity"))
        balance = stock_balance(organization=self.org, material=self.material)
        response = self.client.get(reverse("inventory:movement_report", args=[self.org.pk]), {"material": self.material.pk, "desde": "2026-12-10", "hasta": "2026-12-10"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "report:first"); self.assertContains(response, "report:last")
        self.assertNotContains(response, "report:next"); self.assertNotContains(response, "report:second")
        self.assertLess(response.content.find(b"report:last"), response.content.find(b"report:first"))
        self.assertContains(response, "-2,000000"); self.assertContains(response, "ml"); self.assertContains(response, "Salida")\n        self.assertEqual(InventoryMovement.objects.get(source_reference="report:last").quantity, Decimal("-2.000000"))
        self.assertEqual(before, list(InventoryMovement.objects.values_list("source_reference", "quantity")))
        self.assertEqual(balance, stock_balance(organization=self.org, material=self.material))
    def test_invalid_dates_and_inverted_one_day_are_400(self):
        url = reverse("inventory:movement_report", args=[self.org.pk])
        for params in ({"desde": "2026-02-30"}, {"hasta": "9999-12-31"}, {"desde": "2026-12-10", "hasta": "2026-12-09"}):
            self.assertEqual(self.client.get(url, params).status_code, 400)
    def test_invalid_and_foreign_material_filters_are_denied(self):
        url = reverse("inventory:movement_report", args=[self.org.pk])
        self.assertEqual(self.client.get(url, {"material": "bad"}).status_code, 403)
        self.assertEqual(self.client.get(url, {"material": self.foreign.pk}).status_code, 403)
    def test_administration_can_read_and_bartender_cannot(self):
        url = reverse("inventory:movement_report", args=[self.org.pk])
        self.client.login(username="report-admin", password="x"); self.assertEqual(self.client.get(url).status_code, 200)
        self.client.login(username="report-bartender", password="x"); self.assertEqual(self.client.get(url).status_code, 403)
    def test_other_organization_is_isolated(self):
        self.client.login(username="report-user", password="x")
        foreign = InventoryMovement.objects.create(organization=self.other, raw_material=self.foreign, quantity=Decimal("3.000000"), unit=self.unit, movement_type="initial", source_reference="t14-initial:t24foreign", actor=None, actor_label="Sistema")\n        response = self.client.get(reverse("inventory:movement_report", args=[self.org.pk]))\n        self.assertEqual(response.status_code, 200)\n        self.assertNotContains(response, foreign.source_reference)\n        self.assertEqual(self.client.get(reverse("inventory:movement_report", args=[self.other.pk])).status_code, 404)
