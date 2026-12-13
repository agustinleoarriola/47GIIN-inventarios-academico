from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.units.models import Unit
from .models import InventoryMovement

class MovementReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org=Organization.objects.create(code="report-org",display_name="Organización informe")
        cls.other=Organization.objects.create(code="report-other",display_name="Otra organización")
        cls.unit=Unit.objects.get(code="ml")
        cls.material=RawMaterial.objects.create(organization=cls.org,code="report-mat",name="Material informe",base_unit=cls.unit)
        cls.foreign=RawMaterial.objects.create(organization=cls.other,code="foreign-mat",name="Material externo",base_unit=cls.unit)
        cls.user=get_user_model().objects.create_user(username="report-user",password="x")
        cls.bartender=get_user_model().objects.create_user(username="report-bartender",password="x")
        OrganizationMembership.objects.create(organization=cls.org,user=cls.user,profile=OrganizationMembership.Profile.RESPONSABLE)
        OrganizationMembership.objects.create(organization=cls.org,user=cls.bartender,profile=OrganizationMembership.Profile.BARTENDER)
    def setUp(self):
        self.client.login(username="report-user",password="x")
    def movement(self, when, ref, material=None):
        return InventoryMovement.objects.create(organization=self.org,raw_material=material or self.material,quantity=Decimal("10.000000"),unit=self.unit,movement_type="initial",occurred_at=when,actor=self.user,actor_label=self.user.username,source_reference=ref)
    def test_filters_inclusive_dates_and_material(self):
        day=timezone.now().replace(hour=12,minute=0,second=0,microsecond=0)
        self.movement(day,"report:inside")
        self.movement(day-timedelta(days=1),"report:outside")
        response=self.client.get(reverse("inventory:movement_report",args=[self.org.pk]),{"material":self.material.pk,"desde":day.date().isoformat(),"hasta":day.date().isoformat()})
        self.assertContains(response,"report:inside"); self.assertNotContains(response,"report:outside")
    def test_read_only_report_does_not_change_balance(self):
        self.movement(timezone.now(),"report:read")
        response=self.client.get(reverse("inventory:movement_report",args=[self.org.pk]))
        self.assertEqual(response.status_code,200); self.assertEqual(InventoryMovement.objects.count(),1)
    def test_foreign_material_filter_is_denied(self):
        response=self.client.get(reverse("inventory:movement_report",args=[self.org.pk]),{"material":self.foreign.pk})
        self.assertEqual(response.status_code,403)
    def test_bartender_cannot_consult(self):
        self.client.login(username="report-bartender",password="x")
        response=self.client.get(reverse("inventory:movement_report",args=[self.org.pk]))
        self.assertEqual(response.status_code,403)
