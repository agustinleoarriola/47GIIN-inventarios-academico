from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.test import TestCase
from django.urls import reverse

from apps.access.models import Organization, OrganizationMembership
from apps.inventory.models import InventoryMovement
from apps.inventory.services import stock_balance
from apps.preparations.models import Preparation
from apps.units.models import Unit
from .models import CommercialPresentation, RawMaterial, Supplier


class ReplenishmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(code="puerto", display_name="Barra del Puerto")
        cls.other = Organization.objects.create(code="sierra", display_name="Barra de la Sierra")
        cls.users = {}
        for role in OrganizationMembership.Profile:
            user = get_user_model().objects.create_user(username=role.value)
            OrganizationMembership.objects.create(organization=cls.org, user=user, profile=role)
            cls.users[role.name] = user
        cls.material = RawMaterial.objects.create(organization=cls.org, code="limon", name="Zumo de limón", base_unit_id="ml")
        cls.pack = CommercialPresentation.objects.create(material=cls.material, code="botella", name="Botella de limón",
                                                         package_unit_id="ml", package_quantity=Decimal("750"))
        cls.supplier = Supplier.objects.create(organization=cls.org, name="Huerta de Abril", code="abril")
        cls.foreign = Supplier.objects.create(organization=cls.other, name="Huerta de Mayo", code="mayo")

    def setUp(self):
        self.client.force_login(self.users["RESPONSABLE"])
        self.url = reverse("catalog:replenishment_detail", args=[self.org.pk, self.material.pk])
        self.assignment = reverse("catalog:assign_supplier", args=[self.org.pk, self.pack.pk])
        self.data = {"minimum_stock": "0", "target_stock": "0.000001", "replenishment_presentation": self.pack.pk}

    def test_exact_limits_and_no_inventory_effects(self):
        InventoryMovement.objects.create(organization=self.org, raw_material=self.material, quantity=Decimal("500"),
                                         unit_id="ml", movement_type="initial", actor_label="Carga inicial",
                                         source_reference="t14-initial:limon:v1")
        movements = list(InventoryMovement.objects.values())
        preparations = list(Preparation.objects.values())
        for target in ("0.000001", "999999999999999999.999999"):
            self.assertRedirects(self.client.post(self.url, dict(self.data, target_stock=target)), self.url)
            self.material.refresh_from_db()
            self.assertEqual(self.material.minimum_stock, 0)
            self.assertEqual(self.material.target_stock, Decimal(target))
        self.assertEqual(list(InventoryMovement.objects.values()), movements)
        self.assertEqual(list(Preparation.objects.values()), preparations)
        self.assertEqual(stock_balance(organization=self.org, material=self.material), Decimal("500"))
        self.assertRedirects(self.client.post(self.url, {key: "" for key in self.data}), self.url)
        self.material.refresh_from_db()
        self.assertEqual(self.material.replenishment_status, "Sin configurar")

    def test_invalid_thresholds_do_not_persist(self):
        for minimum, target, pack in (("-1","1",self.pack.pk), ("1","1",self.pack.pk), ("2","1",self.pack.pk),
                                     ("0","0.0000001",self.pack.pk), ("0","1000000000000000000",self.pack.pk),
                                     ("0","",""), ("","1",self.pack.pk), ("0","1","")):
            with self.subTest(minimum=minimum, target=target, pack=pack):
                response = self.client.post(self.url, dict(minimum_stock=minimum,target_stock=target,replenishment_presentation=pack))
                self.assertTrue(response.context["form"].errors)
                self.material.refresh_from_db()
                self.assertIsNone(self.material.minimum_stock)
        with self.assertRaises(IntegrityError), transaction.atomic():
            QuerySet(model=RawMaterial).filter(pk=self.material.pk).update(minimum_stock=0)

    def test_reject_foreign_inactive_and_incompatible_packages(self):
        other_material = RawMaterial.objects.create(organization=self.other, name="Zumo de pera", code="pera", base_unit_id="ml")
        other_pack = CommercialPresentation.objects.create(material=other_material, name="Botella de pera",
                                                           code="botella", package_quantity=1, package_unit_id="ml")
        self.assertTrue(self.client.post(self.url, dict(self.data, replenishment_presentation=other_pack.pk)).context["form"].errors)
        for route, pk in (("replenishment_detail", other_material.pk), ("assign_supplier", other_pack.pk)):
            foreign_record = reverse("catalog:" + route, args=[self.org.pk, pk])
            self.assertEqual(self.client.get(foreign_record).status_code, 404)
            self.assertEqual(self.client.post(foreign_record, self.data).status_code, 404)
        Unit.objects.create(code="microvol", name="Unidad de prueba", dimension="volume", factor_to_base=Decimal("0.0000001"))
        for changes in ({"is_active":False}, {"is_active":True,"package_unit_id":"g"}, {"package_unit_id":"microvol","package_quantity":1}):
            # Simula datos heredados anteriores a las protecciones del gestor público.
            QuerySet(model=CommercialPresentation).filter(pk=self.pack.pk).update(**changes)
            self.assertTrue(self.client.post(self.url,self.data).context["form"].errors)
        self.material.refresh_from_db()
        self.assertIsNone(self.material.replenishment_presentation_id)

    def test_historical_configuration_after_deactivation(self):
        self.assertRedirects(self.client.post(self.url,self.data),self.url)
        for instance in (self.material,self.pack):
            instance.refresh_from_db()
            instance.is_active = False
            instance.save(update_fields=["is_active"])
            self.material.refresh_from_db()
            self.assertEqual(self.material.replenishment_status,"Suspendida")
            self.assertEqual(self.material.replenishment_presentation_id,self.pack.pk)
            self.assertContains(self.client.get(self.url),"Suspendida")
            if instance == self.material:
                self.assertEqual(self.client.post(self.url, self.data).status_code, 404)
            instance.is_active = True
            instance.save(update_fields=["is_active"])

    def test_supplier_history_and_assignment_rules(self):
        self.assertIsNone(self.pack.supplier_id)
        self.assertRedirects(self.client.post(self.assignment, {"supplier":self.supplier.pk}),self.url)
        self.supplier.is_active = False
        self.supplier.save(update_fields=["is_active"])
        self.assertContains(self.client.get(self.url),"Huerta de Abril (proveedor inactivo)")
        self.pack.refresh_from_db()
        self.pack.save()
        self.assertEqual(self.pack.supplier_id,self.supplier.pk)
        self.assertRedirects(self.client.post(self.assignment, {"supplier":""}),self.url)
        for supplier in (self.foreign,self.supplier):
            self.assertTrue(self.client.post(self.assignment,{"supplier":supplier.pk}).context["form"].errors)
            self.pack.supplier = supplier
            with self.assertRaises(ValidationError):
                self.pack.save()
        self.pack.refresh_from_db()
        self.supplier.refresh_from_db()
        self.assertIsNone(self.pack.supplier_id)
        self.assertFalse(self.supplier.is_active)

    def test_roles_and_memberships_on_direct_routes(self):
        for role, expected in (("ADMINISTRACION",200),("BARTENDER",403)):
            self.client.force_login(self.users[role])
            self.assertEqual(self.client.get(self.url).status_code,expected)
            self.assertEqual(self.client.post(self.url,self.data).status_code,403)
            self.assertEqual(self.client.post(self.assignment,{"supplier":self.supplier.pk}).status_code,403)
        self.client.force_login(self.users["RESPONSABLE"])
        for route, pk in (("replenishment_detail",self.material.pk),("assign_supplier",self.pack.pk)):
            foreign_url = reverse("catalog:"+route,args=[self.other.pk,pk])
            self.assertEqual(self.client.post(foreign_url,self.data).status_code,404)
        self.org.is_active = False
        self.org.save(update_fields=["is_active"])
        self.assertEqual(self.client.post(self.url,self.data).status_code,404)
        self.org.is_active = True
        self.org.save(update_fields=["is_active"])
        self.users["RESPONSABLE"].organization_memberships.update(is_active=False)
        self.assertEqual(self.client.post(self.assignment,{"supplier":self.supplier.pk}).status_code,404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code,302)

    def test_supplier_cannot_move_after_assignment(self):
        self.pack.supplier = self.supplier
        self.pack.save(update_fields=["supplier"])
        self.supplier.organization = self.other
        with self.assertRaises(ValidationError):
            self.supplier.save()
        with self.assertRaises(ValidationError):
            self.supplier.save(update_fields=["organization"])
        with self.assertRaises(ValidationError):
            Supplier.objects.filter(pk=self.supplier.pk).update(organization_id=self.other.pk)
        with self.assertRaises(ValidationError):
            Supplier.objects.bulk_update([self.supplier], ["organization"])
        self.pack.refresh_from_db()
        self.assertEqual(self.pack.supplier.organization_id, self.pack.material.organization_id)

    def test_catalogue_bulk_and_instance_relationships(self):
        other = RawMaterial.objects.create(organization=self.other, name="Zumo de pera",
                                           code="pera", base_unit_id="ml")
        self.pack.material = other
        with self.assertRaises(ValidationError):
            self.pack.save(update_fields=["material"])
        for instance, field, value in (
            (self.pack, "material", other), (self.pack, "supplier", self.foreign),
            (self.pack, "package_quantity", Decimal("-1")),
            (self.material, "organization", self.other), (self.material, "target_stock", Decimal("-1")),
        ):
            manager = type(instance).objects
            with self.subTest(field=field):
                setattr(instance, field, value)
                with self.assertRaises(ValidationError):
                    manager.filter(pk=instance.pk).update(**{field: value})
                with self.assertRaises(ValidationError):
                    manager.bulk_update([instance], [field])
                with self.assertRaises(ValidationError):
                    manager.bulk_create([instance], update_conflicts=True, update_fields=[field],
                                        unique_fields=["pk"])
        self.pack.refresh_from_db()
        self.material.refresh_from_db()
        self.assertEqual(self.pack.material_id, self.material.pk)
        self.assertIsNone(self.pack.supplier_id)
        self.assertIsNone(self.material.target_stock)

    def test_status_requires_complete_representable_thresholds(self):
        self.assertEqual(self.material.replenishment_status, "Sin configurar")
        for minimum, target, pack in (
            (None, Decimal("1"), self.pack), (Decimal("0"), None, self.pack),
            (Decimal("0"), Decimal("1"), None), (Decimal("-1"), Decimal("1"), self.pack),
            (Decimal("2"), Decimal("2"), self.pack), (Decimal("2"), Decimal("1"), self.pack),
            (Decimal("0"), Decimal("0.0000001"), self.pack),
        ):
            with self.subTest(minimum=minimum, target=target, pack=pack):
                self.material.minimum_stock = minimum
                self.material.target_stock = target
                self.material.replenishment_presentation = pack
                self.assertEqual(self.material.replenishment_status, "Suspendida")

    def test_reverse_managers_cannot_reassign_catalogue_relationships(self):
        for relation, record in (
            (self.other.suppliers, self.supplier), (self.other.raw_materials, self.material),
            (self.foreign.presentations, self.pack),
        ):
            with self.subTest(model=type(record).__name__), self.assertRaises(ValidationError):
                relation.add(record)
        self.supplier.refresh_from_db()
        self.material.refresh_from_db()
        self.pack.refresh_from_db()
        self.assertEqual(self.supplier.organization_id, self.org.pk)
        self.assertEqual(self.material.organization_id, self.org.pk)
        self.assertIsNone(self.pack.supplier_id)
