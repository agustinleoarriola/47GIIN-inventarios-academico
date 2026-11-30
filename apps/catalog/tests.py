from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.access.models import Organization, OrganizationMembership
from apps.units.models import Unit

from .models import CommercialPresentation, RawMaterial


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.organization = Organization.objects.create(
            code="i1-demo", display_name="Organización académica de demostración"
        )
        cls.ml = Unit.objects.get(code="ml")
        cls.liter = Unit.objects.get(code="L")
        cls.gram = Unit.objects.get(code="g")
        cls.responsable = get_user_model().objects.create_user(
            username="catalog_responsable", password="test-password-01"
        )
        cls.admin = get_user_model().objects.create_user(
            username="catalog_admin", password="test-password-02"
        )
        cls.bartender = get_user_model().objects.create_user(
            username="catalog_bartender", password="test-password-03"
        )
        cls.responsable_membership = OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.responsable,
            profile=OrganizationMembership.Profile.RESPONSABLE,
        )
        cls.admin_membership = OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.admin,
            profile=OrganizationMembership.Profile.ADMINISTRACION,
        )
        cls.bartender_membership = OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.bartender,
            profile=OrganizationMembership.Profile.BARTENDER,
        )

    def test_pt_i1_06_seeded_catalog_persists_and_shows_exact_equivalences(self):
        call_command("seed_i1_catalog")
        call_command("seed_i1_catalog")
        self.client.force_login(self.responsable)
        response = self.client.get(reverse("catalog:material_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Concentrado ficticio de muestra")
        self.assertContains(response, "700,000000 ml")
        self.assertContains(response, "Esencia ficticia de muestra")
        self.assertContains(response, "50,000000 ml")
        self.assertEqual(RawMaterial.objects.filter(organization=self.organization).count(), 2)
        self.assertEqual(
            CommercialPresentation.objects.filter(material__organization=self.organization).count(), 2
        )

    def test_administration_can_consult_catalog(self):
        call_command("seed_i1_catalog")
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("catalog:material_list")).status_code, 200)

    def test_bartender_is_denied_by_server(self):
        self.client.force_login(self.bartender)
        self.assertEqual(self.client.get(reverse("catalog:material_list")).status_code, 403)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("catalog:material_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_inactive_membership_is_denied(self):
        self.responsable_membership.is_active = False
        self.responsable_membership.save(update_fields=["is_active"])
        self.client.force_login(self.responsable)
        self.assertEqual(self.client.get(reverse("catalog:material_list")).status_code, 403)

    def test_inactive_organization_is_denied(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])
        self.client.force_login(self.responsable)
        self.assertEqual(self.client.get(reverse("catalog:material_list")).status_code, 403)

    def test_materials_from_other_organizations_are_not_rendered(self):
        call_command("seed_i1_catalog")
        other = Organization.objects.create(code="otra-demo", display_name="Otra organización ficticia")
        foreign = RawMaterial.objects.create(
            organization=other, code="solo-otra", name="Registro de otra organización", base_unit=self.ml
        )
        CommercialPresentation.objects.create(
            material=foreign, code="presentacion-otra", name="Envase ficticio", 
            package_quantity=Decimal("0.7"), package_unit=self.liter
        )
        self.client.force_login(self.responsable)
        response = self.client.get(reverse("catalog:material_list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Registro de otra organización")
        self.assertContains(response, "Concentrado ficticio de muestra")

    def test_presentation_rejects_incompatible_dimensions(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="masa-demo", name="Muestra ficticia de masa", base_unit=self.gram
        )
        with self.assertRaises(ValidationError):
            CommercialPresentation.objects.create(
                material=material, code="volumen-demo", name="Presentación incompatible",
                package_quantity=Decimal("0.7"), package_unit=self.liter,
            )

    def test_presentation_create_rejects_nonrepresentable_quantity(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="precision-demo", name="Muestra de precisión", base_unit=self.ml
        )
        with self.assertRaises(ValidationError):
            CommercialPresentation.objects.create(
                material=material, code="precision-incorrecta", name="Escala excesiva",
                package_quantity=Decimal("0.7000009"), package_unit=self.liter,
            )

    def test_presentation_rejects_zero_or_negative_quantity(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="positive-demo", name="Muestra positiva", base_unit=self.ml
        )
        for quantity in (Decimal("0"), Decimal("-0.1")):
            with self.subTest(quantity=quantity), self.assertRaises(ValidationError):
                CommercialPresentation.objects.create(
                    material=material, code=f"bad-{str(quantity).replace('.', '-')}",
                    name="Cantidad inválida", package_quantity=quantity, package_unit=self.liter,
                )
