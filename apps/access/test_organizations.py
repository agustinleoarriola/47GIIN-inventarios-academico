"""Pruebas de aceptación T18: organización, permisos y aislamiento."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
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
        cls.organization = Organization.objects.create(code="i1-demo", display_name="Barra Central")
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
                self.assertContains(detail, "i1-demo")
                self.client.logout()

    def test_read_routes_support_head_and_reject_other_methods(self):
        self.client.force_login(self.users["responsable"])
        urls = (
            reverse("access:organization_list"),
            reverse("access:organization_detail", args=[self.organization.pk]),
        )
        for url in urls:
            with self.subTest(url=url, method="HEAD"):
                response = self.client.head(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, b"")
            for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"):
                with self.subTest(url=url, method=method):
                    response = self.client.generic(method, url)
                    self.assertEqual(response.status_code, 405)
                    self.assertEqual(set(response.headers["Allow"].split(", ")), {"GET", "HEAD"})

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

    def test_other_organization_administration_cannot_use_foreign_urls_or_posts(self):
        self.client.force_login(self.other_admin)
        own_detail = self.client.get(
            reverse("access:organization_detail", args=[self.other_organization.pk])
        )
        self.assertEqual(own_detail.status_code, 200)
        detail = self.client.get(reverse("access:organization_detail", args=[self.organization.pk]))
        self.assertEqual(detail.status_code, 404)
        edit_form = self.client.get(reverse("access:organization_update", args=[self.organization.pk]))
        self.assertEqual(edit_form.status_code, 404)
        update = self.client.post(
            reverse("access:organization_update", args=[self.organization.pk]),
            {"display_name": "Alteración ajena"},
        )
        self.assertEqual(update.status_code, 404)
        deactivate = self.client.post(
            reverse("access:organization_deactivate", args=[self.organization.pk])
        )
        self.assertEqual(deactivate.status_code, 404)
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.display_name, "Barra Central")
        self.assertTrue(self.organization.is_active)

    def test_inactive_organization_cannot_be_listed_or_accessed_by_direct_get_or_post(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])
        self.client.force_login(self.users["administracion"])
        self.assertEqual(self.client.get(reverse("access:organization_list")).status_code, 403)
        for route in ("organization_detail", "organization_update"):
            with self.subTest(route=route):
                response = self.client.get(reverse(f"access:{route}", args=[self.organization.pk]))
                self.assertEqual(response.status_code, 404)
        for route in ("organization_update", "organization_deactivate"):
            with self.subTest(post_route=route):
                response = self.client.post(
                    reverse(f"access:{route}", args=[self.organization.pk]),
                    {"display_name": "No se debe guardar"},
                )
                self.assertEqual(response.status_code, 404)
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.display_name, "Barra Central")
        self.assertFalse(self.organization.is_active)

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
        protected = self.client.get(reverse("access:protected_test"))
        self.assertEqual(protected.status_code, 200)
        self.assertNotContains(protected, reverse("access:organization_create"))
        organization_list = self.client.get(reverse("access:organization_list"))
        self.assertEqual(organization_list.status_code, 200)
        self.assertNotContains(organization_list, reverse("access:organization_create"))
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
        protected = self.client.get(reverse("access:protected_test"))
        self.assertContains(protected, reverse("access:organization_create"))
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

    def test_group_permission_or_superuser_status_alone_does_not_grant_create(self):
        permission = Permission.objects.get(
            content_type__app_label="access", codename="create_organization"
        )
        group = Group.objects.create(name="t18-create-org")
        group.permissions.add(permission)
        group_user = get_user_model().objects.create_user(
            username="t18_group_only", password="test-password-only"
        )
        group_user.groups.add(group)
        OrganizationMembership.objects.create(
            organization=self.organization,
            user=group_user,
            profile=OrganizationMembership.Profile.ADMINISTRACION,
        )
        self.assertTrue(group_user.has_perm("access.create_organization"))
        self.client.force_login(group_user)
        create_url = reverse("access:organization_create")
        self.assertNotContains(
            self.client.get(reverse("access:protected_test")), create_url
        )
        self.assertEqual(self.client.get(create_url).status_code, 403)
        self.assertEqual(
            self.client.post(
                create_url, {"code": "grupo-no-valido", "display_name": "No autorizada"}
            ).status_code,
            403,
        )
        self.assertFalse(Organization.objects.filter(code="grupo-no-valido").exists())

        superuser = get_user_model().objects.create_superuser(
            username="t18_superuser_only", email="t18@example.invalid", password="test-password-only"
        )
        OrganizationMembership.objects.create(
            organization=self.organization,
            user=superuser,
            profile=OrganizationMembership.Profile.ADMINISTRACION,
        )
        self.assertTrue(superuser.has_perm("access.create_organization"))
        self.client.force_login(superuser)
        self.assertNotContains(
            self.client.get(reverse("access:protected_test")), create_url
        )
        self.assertEqual(self.client.get(create_url).status_code, 403)
        self.assertEqual(
            self.client.post(
                create_url, {"code": "superuser-no-valido", "display_name": "No autorizada"}
            ).status_code,
            403,
        )
        self.assertFalse(Organization.objects.filter(code="superuser-no-valido").exists())

    def test_explicit_creator_without_membership_is_routed_to_creation_form_after_login(self):
        creator = get_user_model().objects.create_user(
            username="t18_creator_no_membership", password="test-password-only"
        )
        permission = Permission.objects.get(
            content_type__app_label="access", codename="create_organization"
        )
        creator.user_permissions.add(permission)
        self.assertFalse(
            OrganizationMembership.objects.filter(user=creator, is_active=True).exists()
        )
        response = self.client.post(
            reverse("login"),
            {"username": "t18_creator_no_membership", "password": "test-password-only"},
        )
        create_url = reverse("access:organization_create")
        self.assertRedirects(response, create_url, fetch_redirect_response=False)
        form_page = self.client.get(create_url)
        self.assertEqual(form_page.status_code, 200)
        self.assertContains(form_page, "Alta de organización")
        self.assertContains(form_page, "Esta cuenta no tiene una membresía activa")
        self.assertNotContains(form_page, reverse("access:organization_list"))
        self.assertFalse(
            OrganizationMembership.objects.filter(user=creator, is_active=True).exists()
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
        with self.assertRaises(ValidationError):
            Organization.objects.filter(pk=self.organization.pk).update(code="update-masivo")
        self.organization.refresh_from_db()
        self.organization.code = "bulk-update"
        with self.assertRaises(ValidationError):
            Organization.objects.bulk_update([self.organization], ["code"])
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.code, "i1-demo")
        self.assertTrue(RawMaterial.objects.filter(pk=self.material.pk).exists())


    def test_t27_navigation_links_follow_real_profiles_and_logout_is_unique(self):
        for role in ("bartender", "responsable", "administracion"):
            with self.subTest(role=role):
                self.client.force_login(self.users[role])
                if role == "bartender":
                    response = self.client.get(reverse("preparations:create"))
                    self.assertEqual(response.status_code, 200)
                else:
                    response = self.client.get(
                        reverse("access:organization_detail", args=[self.organization.pk])
                    )
                    self.assertEqual(response.status_code, 200)
                content = response.content.decode()
                self.assertEqual(content.count("Cerrar sesión"), 1)
                self.assertContains(response, self.organization.display_name)
                if role == "bartender":
                    self.assertContains(response, reverse("preparations:create"))
                    self.assertNotContains(response, reverse("catalog:material_list"))
                    self.assertNotContains(response, reverse("recipes:recipe_list"))
                    self.assertNotContains(response, reverse("access:organization_detail", args=[self.organization.pk]))
                else:
                    self.assertContains(response, reverse("catalog:supplier_list", args=[self.organization.pk]))
                    self.assertContains(response, reverse("catalog:replenishment_list", args=[self.organization.pk]))
                    self.assertContains(response, reverse("recipes:recipe_list"))
                    self.assertContains(response, reverse("catalog:material_list"))
                    self.assertNotContains(response, reverse("preparations:create"))
                self.client.logout()

    def test_t27_bartender_login_redirects_to_an_authorized_preparation_flow(self):
        response = self.client.post(
            reverse("login"),
            {"username": "t18_bartender", "password": "test-password-only"},
        )
        self.assertRedirects(
            response, reverse("preparations:create"), fetch_redirect_response=False
        )
        preparation_page = self.client.get(reverse("preparations:create"))
        self.assertEqual(preparation_page.status_code, 200)
        self.assertContains(preparation_page, "Registrar preparación")
        self.assertEqual(preparation_page.content.decode().count("Cerrar sesión"), 1)

    def test_t27_external_organization_navigation_keeps_its_context(self):
        self.client.force_login(self.other_admin)
        response = self.client.get(
            reverse("access:organization_detail", args=[self.other_organization.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.other_organization.display_name)
        self.assertContains(
            response, reverse("catalog:supplier_list", args=[self.other_organization.pk])
        )
        self.assertContains(
            response, reverse("catalog:replenishment_list", args=[self.other_organization.pk])
        )
        catalog_url = reverse("catalog:material_list")
        self.assertNotContains(response, f'href="{catalog_url}"')
        self.assertNotContains(response, reverse("recipes:recipe_list"))
        self.assertNotContains(response, reverse("preparations:create"))

    def test_t27_authorized_module_navigation_is_read_only_and_denials_remain(self):
        from django.apps import apps
        from apps.preparations.models import Preparation

        tracked_models = [
            InventoryMovement,
            Preparation,
            *apps.get_app_config("replenishment").get_models(),
        ]
        before = {
            model._meta.label: list(model.objects.order_by("pk").values())
            for model in tracked_models
        }
        self.client.force_login(self.users["responsable"])
        urls = (
            reverse("access:organization_detail", args=[self.organization.pk]),
            reverse("catalog:supplier_list", args=[self.organization.pk]),
            reverse("catalog:replenishment_list", args=[self.organization.pk]),
            reverse("catalog:material_list"),
            reverse("recipes:recipe_list"),
            reverse("replenishment:overview", args=[self.organization.pk]),
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        after = {
            model._meta.label: list(model.objects.order_by("pk").values())
            for model in tracked_models
        }
        self.assertEqual(after, before)

        self.client.force_login(self.users["bartender"])
        self.assertEqual(self.client.get(reverse("access:protected_test")).status_code, 403)
        self.assertEqual(self.client.get(reverse("catalog:material_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("recipes:recipe_list")).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("access:organization_detail", args=[self.organization.pk])).status_code,
            403,
        )


    def test_t27_bartender_without_demo_organization_gets_a_valid_scoped_landing_page(self):
        external_bartender = get_user_model().objects.create_user(
            username="t27_external_bartender", password="test-password-only"
        )
        OrganizationMembership.objects.create(
            organization=self.other_organization,
            user=external_bartender,
            profile=OrganizationMembership.Profile.BARTENDER,
        )
        response = self.client.post(
            reverse("login"),
            {"username": "t27_external_bartender", "password": "test-password-only"},
        )
        landing = reverse("access:bartender_home", args=[self.other_organization.pk])
        self.assertRedirects(response, landing, fetch_redirect_response=False)
        page = self.client.get(landing)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, self.other_organization.display_name)
        self.assertContains(page, "demostración")
        self.assertNotContains(page, reverse("preparations:create"))
        self.client.force_login(self.other_admin)
        self.assertEqual(self.client.get(landing).status_code, 403)
