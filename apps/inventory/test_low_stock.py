from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.units.models import Unit
from .models import InventoryMovement

class LowStockReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org=Organization.objects.create(code="low-org",display_name="Organización stock")
        cls.other=Organization.objects.create(code="low-other",display_name="Otra organización")
        unit=Unit.objects.get(code="ml")
        cls.material=RawMaterial.objects.create(organization=cls.org,code="low-mat",name="Material stock",base_unit=unit)
        cls.foreign=RawMaterial.objects.create(organization=cls.other,code="low-foreign",name="Material externo",base_unit=unit)
        User=get_user_model(); cls.responsable=User.objects.create_user(username="low-responsable",password="x"); cls.admin=User.objects.create_user(username="low-admin",password="x"); cls.bartender=User.objects.create_user(username="low-bartender",password="x")
        for user,profile in ((cls.responsable,OrganizationMembership.Profile.RESPONSABLE),(cls.admin,OrganizationMembership.Profile.ADMINISTRACION),(cls.bartender,OrganizationMembership.Profile.BARTENDER)):
            OrganizationMembership.objects.create(organization=cls.org,user=user,profile=profile)
    def url(self): return reverse("inventory:low_stock_report",args=[self.org.pk])
    def test_unconfigured_material_is_excluded_and_read_has_no_effect(self):
        self.client.login(username="low-responsable",password="x")
        before=RawMaterial.objects.count(); response=self.client.get(self.url())
        self.assertEqual(response.status_code,200); self.assertNotContains(response,self.material.name); self.assertEqual(before,RawMaterial.objects.count()); self.assertEqual(InventoryMovement.objects.count(),0)
    def test_administration_can_read_bartender_cannot(self):
        self.client.login(username="low-admin",password="x"); self.assertEqual(self.client.get(self.url()).status_code,200)
        self.client.login(username="low-bartender",password="x"); self.assertEqual(self.client.get(self.url()).status_code,403)
    def test_other_organization_isolated(self):
        self.client.login(username="low-responsable",password="x")
        self.assertEqual(self.client.get(reverse("inventory:low_stock_report",args=[self.other.pk])).status_code,404)
