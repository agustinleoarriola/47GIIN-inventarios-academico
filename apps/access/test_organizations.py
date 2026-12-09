"""Pruebas de aceptación T18: organización, permisos y aislamiento."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import RawMaterial
from apps.inventory.models import InventoryMovement
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.models import Unit

from .models import Organization, OrganizationMembership


class OrganizationCrudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.organization = Organization.objects.create(code="central", display_name="Barra Central")
        cls.other_organization = Organization.objects.create(code="norte", display_name="Barra Norte")
        cls.users = {}
        for role, profile in (
            ("bartender", OrganizationMembership.Profile.BARTENDER),
            ("responsable", OrganizationMembership.Profile.RESPONSABLE),
            ("administracion", OrganizationMembership.Profile.ADMINISTRACION),
        ):
            user = User.objects.create_user(username=f"t18_{role}", password="test-password-only")
            OrganizationMembership.objects.create(
                organization=cls.organization, user=user, profile=profile
            )
            cls.users[role] = user
        cls.other_admin = User.objects.create_user(username="t18_other_admin", password="test-password-only")
        OrganizationMembership.objects.create(
            organization=cls.other_organization,
            user=cls.other_admin,
            profile=OrganizationMembership.Profile.ADMINISTRACION,
        )
        cls.ml = Unit.objects.get(code="ml")
        cls.material = RawMaterial.objects.create(
            organization=cls.organization, code="t18-material", name="Concentrado de cítricos", base_unit=cls.ml
        )
        cls.recipe = Recipe.objects.create(
            organization=cls.organization, code="t18-receta", name="Cóctel de prueba"
        )
        RecipeIngredient.objects.create(
            recipe=cls.recipe, raw_material=cls.material, quantity=Decimal("20"), unit=cls.ml
        )
        InventoryMovement.objects.create(
            organization=cls.organization,
            raw_material=cls.material,
            quantity=Decimal("500"),
            unit=cls.ml,
            movement_type=InventoryMovement.MovementType.INITIAL,
            actor=None,
            actor_label="Carga inicial",
            source_reference="t14-initial:t18-material:v1",
        )

    def test_responsable_and_administration_can_list_and_view_only_their_organization(self):
        for role in ("responsable", "administracion"):
            with self.subTest(role=role):
                self.client.force_login(self.users[role])
                response = self.client.get(reverse("access:organization_list"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Barra Central")
                self.assertNotContains(response, "Barra Norte")
                detail = self.client.get(reverse("access:organization_detail", args=[self.organization.pk]))
                self.assertEqual(detail.status_code, 200)
                self.assertContains(detail, "central")
                self.client.logout()

    def test_bartender_and_anonymous_cannot_read_organization_management(self):
        self.client.force_login(self.users["bartender"])
        self.assertEqual(self.client.get(reverse("access:organization_list")).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("access:organization_detail", args=[self.organization.pk])).status_code,
            403,
        )
        self.client.logout()
        response = self.client.get(reverse("access:organization_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_cross_organization_urls_and_posts_are_not_disclosed(self):
        self.client.force_login(self.users["responsable"])
        detail = self.client.get(reverse("access:organization_detail", args=[self.other_organization.pk]))
        self.assertEqual(detail.status_code, 404)
        update = self.client.post(
            reverse("access:organization_update", args=[self.other_organization.pk]),
            {"display_name": "Alteración ajena"},
        )
        self.assertEqual(update.status_code, 404)
        deactivate = self.client.post(
            reverse("access:organization_deactivate", args=[self.other_organization.pk])
        )
        self.assertEqual(deactivate.status_code, 404)
        self.other_organization.refresh_from_db()
        self.assertEqual(self.other_organization.display_name, "Barra Norte")
        self.assertTrue(self.other_organization.is_active)

    def test_only_active_administration_membership_can_update_or_deactivate(self):
        self.client.force_login(self.users["responsable"])
        url = reverse("access:organization_update", args=[self.organization.pk])
        self.assertEqual(self.client.post(url, {"display_name": "Cambio no autorizado"}).status_code, 403)
        self.assertEqual(
            self.client.post(reverse("access:organization_deactivate", args=[self.organization.pk])).status_code,
            403,
        )
        self.client.force_login(self.users["administracion"])
        self.assertEqual(
            self.client.post(url, {"display_name": "Barra Central Actualizada"}).status_code,
            302,
        )
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.display_name, "Barra Central Actualizada")
        OrganizationMembership.objects.filter(
            organization=self.organization, user=self.users["administracion"]
        ).update(is_active=False)
        self.assertEqual(
            self.client.post(url, {"display_name": "Cambio sin membresía"}).status_code,
            404,
        )
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.display_name, "Barra Central Actualizada")

    def test_global_create_permission_is_explicit_and_never_derived_from_membership(self):
        admin = self.users["administracion"]
        self.client.force_login(admin)
        create_url = reverse("access:organization_create")
        self.assertEqual(self.client.get(create_url).status_code, 403)
        denied = self.client.post(
            create_url, {"code": "sin-permiso", "display_name": "No autorizada"}
        )
        self.assertEqual(denied.status_code, 403)
        self.assertFalse(Organization.objects.filter(code="sin-permiso").exists())
        permission = Permission.objects.get(
            content_type__app_label="access", codename="create_organization"
        )
        admin.user_permissions.add(permission)
        self.client.force_login(admin)
        response = self.client.post(
            create_url, {"code": "nueva-organizacion", "display_name": "Barra del Puerto"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No se han creado membresías ni perfiles")
        created = Organization.objects.get(code="nueva-organizacion")
        self.assertFalse(OrganizationMembership.objects.filter(organization=created).exists())
        self.assertFalse(OrganizationMembership.objects.filter(organization=created, user=admin).exists())
        self.assertEqual(
            self.client.get(reverse("access:organization_detail", args=[created.pk])).status_code,
            404,
        )

    def test_deactivation_preserves_membership_catalog_recipe_and_inventory_history(self):
        membership_ids = list(
            OrganizationMembership.objects.filter(organization=self.organization).values_list("pk", flat=True)
        )
        material_id, recipe_id = self.material.pk, self.recipe.pk
        movement_id = InventoryMovement.objects.get(raw_material=self.material).pk
        self.client.force_login(self.users["administracion"])
        response = self.client.post(
            reverse("access:organization_deactivate", args=[self.organization.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.organization.refresh_from_db()
        self.assertFalse(self.organization.is_active)
        self.assertEqual(
            list(OrganizationMembership.objects.filter(organization=self.organization).values_list("pk", flat=True)),
            membership_ids,
        )
        self.assertTrue(RawMaterial.objects.filter(pk=material_id, organization=self.organization).exists())
        self.assertTrue(Recipe.objects.filter(pk=recipe_id, organization=self.organization).exists())
        self.assertTrue(RecipeIngredient.objects.filter(recipe_id=recipe_id, raw_material_id=material_id).exists())
        self.assertTrue(InventoryMovement.objects.filter(pk=movement_id, organization=self.organization).exists())
        self.assertEqual(
            self.client.get(reverse("access:organization_detail", args=[self.organization.pk])).status_code,
            404,
        )

    def test_physical_deletion_is_rejected_and_code_is_stable(self):
        with self.assertRaises(ValidationError):
            self.organization.delete()
        with self.assertRaises(ValidationError):
            Organization.objects.filter(pk=self.organization.pk).delete()
        self.organization.code = "renamed-code"
        with self.assertRaises(ValidationError):
            self.organization.save()
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.code, "central")
        self.assertTrue(RawMaterial.objects.filter(pk=self.material.pk).exists())
