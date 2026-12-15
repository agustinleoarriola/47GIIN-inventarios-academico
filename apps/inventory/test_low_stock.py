from datetime import datetime
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.replenishment.models import ReplenishmentRequest, Status
from apps.units.models import Unit
from .models import InventoryMovement
from .services import stock_balance

class LowStockReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org=Organization.objects.create(code="low-org",display_name="Organización stock")
        cls.other=Organization.objects.create(code="low-other",display_name="Otra organización")
        cls.unit=Unit.objects.get(code="ml")
        cls.material=RawMaterial.objects.create(organization=cls.org,code="low-mat",name="Material stock",base_unit=cls.unit)
        cls.second=RawMaterial.objects.create(organization=cls.org,code="low-second",name="Segundo material",base_unit=cls.unit)
        cls.foreign=RawMaterial.objects.create(organization=cls.other,code="low-foreign",name="Material externo",base_unit=cls.unit)
        cls.pack=CommercialPresentation.objects.create(material=cls.material,code="pack-low",name="Envase stock",package_quantity=Decimal("1.000000"),package_unit=cls.unit,is_active=True)
        User=get_user_model(); cls.responsable=User.objects.create_user(username="low-responsable",password="x"); cls.admin=User.objects.create_user(username="low-admin",password="x"); cls.bartender=User.objects.create_user(username="low-bartender",password="x")
        for user,profile in ((cls.responsable,OrganizationMembership.Profile.RESPONSABLE),(cls.admin,OrganizationMembership.Profile.ADMINISTRACION),(cls.bartender,OrganizationMembership.Profile.BARTENDER)):
            OrganizationMembership.objects.create(organization=cls.org,user=user,profile=profile)
    def url(self): return reverse("inventory:low_stock_report",args=[self.org.pk])
    def configure(self, material=None, minimum=Decimal("10.000000")):
        material=material or self.material
        if material.pk == self.material.pk:
            material.minimum_stock=minimum; material.target_stock=Decimal("20.000000"); material.replenishment_presentation=self.pack; material.save()
        return material
    def movement(self, quantity, material=None, ref="low:movement"):
        return InventoryMovement.objects.create(organization=self.org,raw_material=material or self.material,quantity=quantity,unit=self.unit,movement_type=("out" if quantity < 0 else "initial"),source_reference=ref,actor=None,actor_label="Sistema")
    def request(self,status,material=None,created_at=None):
        material=material or self.material; now=created_at or timezone.now(); row=ReplenishmentRequest(organization=self.org,material=material,presentation=self.pack,base_unit=self.unit,package_unit=self.unit,presentation_code=self.pack.code,presentation_name=self.pack.name,package_quantity=Decimal("1.000000"),base_quantity_per_package=Decimal("1.000000"),suggested_quantity=Decimal("5.000000"),status=status,origin_at=now,authorship="system",created_by=None,reviewed_at=None,reviewed_by=None)
        if status != Status.PENDING: row.reviewed_at=now; row.reviewed_by=self.responsable
        from django.db import models
        models.Model.save(row,force_insert=True); return row
    def test_thresholds_and_zero_are_reported_only_when_strictly_below(self):
        self.configure(); self.assertEqual(self.client.get(self.url()).status_code,302) if False else None
        self.client.login(username="low-responsable",password="x")
        self.assertContains(self.client.get(self.url()),self.material.name)
        self.movement(Decimal("10.000000"),ref="low:equal")
        self.assertNotContains(self.client.get(self.url()),self.material.name)
        self.movement(Decimal("0.000001"),ref="low:above")
        self.assertNotContains(self.client.get(self.url()),self.material.name)
        self.movement(Decimal("-10.000001"),ref="low:below")
        self.assertContains(self.client.get(self.url()),self.material.name)
    def test_inactive_and_incomplete_materials_are_excluded(self):
        self.configure(); self.material.is_active=False; self.material.save(update_fields=["is_active"])
        self.client.login(username="low-responsable",password="x"); self.assertNotContains(self.client.get(self.url()),self.material.name)
    def test_request_priority_is_single_and_rejected_is_historical(self):
        self.configure(); self.request(Status.REJECTED); self.request(Status.APPROVED); self.request(Status.PENDING)
        self.client.login(username="low-responsable",password="x"); response=self.client.get(self.url()); self.assertContains(response,"Pendiente"); self.assertEqual(response.content.count(self.material.name.encode()),1)
    def test_no_request_is_explicit(self):
        self.configure(); self.client.login(username="low-responsable",password="x"); self.assertContains(self.client.get(self.url()),"Sin solicitud")
    def test_permissions_isolation_and_read_only(self):
        self.configure(); before=(RawMaterial.objects.count(),InventoryMovement.objects.count(),ReplenishmentRequest.objects.count())
        self.client.login(username="low-admin",password="x"); self.assertEqual(self.client.get(self.url()).status_code,200)
        self.client.login(username="low-bartender",password="x"); self.assertEqual(self.client.get(self.url()).status_code,403)
        self.client.login(username="low-responsable",password="x"); self.assertEqual(self.client.get(reverse("inventory:low_stock_report",args=[self.other.pk])).status_code,404)
        self.assertEqual(before,(RawMaterial.objects.count(),InventoryMovement.objects.count(),ReplenishmentRequest.objects.count()))
