from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.access.models import Organization, OrganizationMembership
from .models import Supplier


class SupplierTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="puerto", display_name="Barra del Puerto")
        cls.other = Organization.objects.create(code="sierra", display_name="Barra de la Sierra")
        cls.users = {}
        for role in OrganizationMembership.Profile:
            user = get_user_model().objects.create_user(username=role.value)
            OrganizationMembership.objects.create(organization=cls.org, user=user, profile=role)
            cls.users[role.name] = user
        cls.own = Supplier.objects.create(organization=cls.org, code="huerta", name="Huerta de Abril")
        cls.foreign = Supplier.objects.create(organization=cls.other, code="huerta", name="Huerta de Mayo")

    def url(self, action, supplier=None, org=None):
        args = [(org or self.org).pk]
        if supplier:
            args.append(supplier.pk)
        return reverse("catalog:supplier_" + action, args=args)

    def test_database_uniqueness_and_required_tenant(self):
        for org in (self.org, None):
            with self.subTest(org=org), self.assertRaises(IntegrityError), transaction.atomic():
                Supplier.objects.create(organization=org, code="huerta", name="Huerta del Río")
        self.assertNotEqual(self.own.pk, self.foreign.pk)

    def test_manager_lifecycle_and_forged_fields(self):
        self.client.force_login(self.users["RESPONSABLE"])
        payload = {"name": "Esencias del Valle", "code": "valle", "organization": self.other.pk,
                   "is_active": False, "id": self.foreign.pk}
        self.client.post(self.url("create"), payload)
        supplier = Supplier.objects.get(code="valle", organization=self.org)
        self.assertTrue(supplier.is_active)
        payload["name"] = "Esencias del Prado"
        self.assertRedirects(self.client.post(self.url("update", supplier), payload), self.url("detail", supplier))
        self.assertContains(self.client.get(self.url("detail", supplier)), payload["name"])
        self.assertEqual(self.client.get(self.url("deactivate", supplier)).status_code, 405)
        self.assertRedirects(self.client.post(self.url("deactivate", supplier)), self.url("detail", supplier))
        supplier.refresh_from_db()
        self.assertFalse(supplier.is_active)
        self.assertEqual(supplier.organization, self.org)
        self.assertEqual(self.client.post(self.url("update", supplier), payload).status_code, 404)
        for obj in (supplier, Supplier.objects.filter(pk=supplier.pk)):
            with self.assertRaises(ValidationError):
                obj.delete()
        self.assertContains(self.client.get(self.url("list")), "Inactivo")

    def test_duplicate_form_is_rejected(self):
        self.client.force_login(self.users["RESPONSABLE"])
        response = self.client.post(self.url("create"), {"code": "huerta", "name": "Huerta de Junio"})
        self.assertFormError(response.context["form"], "code", "Este código ya existe en la organización.")
        self.assertEqual(Supplier.objects.count(), 2)

    def test_roles_and_direct_methods(self):
        for role, read_status in (("ADMINISTRACION", 200), ("BARTENDER", 403)):
            self.client.force_login(self.users[role])
            for action, target in (("list", None), ("detail", self.own)):
                self.assertEqual(self.client.get(self.url(action, target)).status_code, read_status)
                self.assertEqual(self.client.post(self.url(action, target)).status_code, 405)
            for action, target in (("create", None), ("update", self.own), ("deactivate", self.own)):
                url = self.url(action, target)
                self.assertEqual(self.client.post(url, {"name": "Cambio", "code": "otro"}).status_code, 403)
                self.assertEqual(self.client.get(url).status_code, 405 if action == "deactivate" else 403)
        self.own.refresh_from_db()
        self.assertTrue(self.own.is_active)
        self.assertEqual(self.own.code, "huerta")

    def test_foreign_urls_and_filtered_list(self):
        self.client.force_login(self.users["RESPONSABLE"])
        self.assertNotContains(self.client.get(self.url("list")), self.foreign.name)
        for action in ("detail", "update", "deactivate"):
            method = self.client.get if action == "detail" else self.client.post
            self.assertEqual(method(self.url(action, self.foreign)).status_code, 404)
        self.assertEqual(self.client.post(self.url("create", org=self.other)).status_code, 404)

    def test_anonymous_inactive_membership_and_inactive_organization(self):
        url = self.url("update", self.own)
        self.assertEqual(self.client.get(url).status_code, 302)
        manager = self.users["RESPONSABLE"]
        self.client.force_login(manager)
        membership = manager.organization_memberships.get()
        for inactive, active in ((membership, self.org), (self.org, membership)):
            inactive.is_active = False
            inactive.save()
            active.is_active = True
            active.save()
            self.assertEqual(self.client.get(self.url("list")).status_code, 404)
            self.assertEqual(self.client.post(url, {"name": "Cambio", "code": "otro"}).status_code, 404)
