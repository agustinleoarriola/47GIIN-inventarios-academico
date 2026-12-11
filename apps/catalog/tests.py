from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db.models import QuerySet
from django.test import TestCase
from django.urls import reverse

from apps.access.models import Organization, OrganizationMembership
from apps.inventory.models import InventoryMovement
from apps.inventory.services import stock_balance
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
            username="catalog_responsable"
        )
        cls.admin = get_user_model().objects.create_user(
            username="catalog_admin"
        )
        cls.bartender = get_user_model().objects.create_user(
            username="catalog_bartender"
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
        from io import StringIO

        organization_id = self.organization.pk
        memberships_before = list(OrganizationMembership.objects.filter(
            organization=self.organization
        ).order_by("pk").values_list("pk", "user_id", "profile", "is_active"))
        call_command("seed_i1_demo", stdout=StringIO())
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.pk, organization_id)
        self.assertEqual(self.organization.display_name, "Barra Central")
        memberships_after = set(OrganizationMembership.objects.filter(
            organization=self.organization
        ).values_list("pk", "user_id", "profile", "is_active"))
        self.assertTrue(set(memberships_before).issubset(memberships_after))

        call_command("seed_i1_catalog")
        legacy_syrup = RawMaterial.objects.create(
            organization=self.organization,
            code="demo-jarabe",
            name="Jarabe ficticio de prueba",
            base_unit=self.ml,
            is_active=True,
        )
        legacy_syrup_id = legacy_syrup.pk
        syrup_presentation = CommercialPresentation.objects.create(
            material=legacy_syrup,
            code="jarabe-050",
            name="Botella de jarabe de 0,5 L",
            package_quantity=Decimal("0.5"),
            package_unit=self.liter,
            is_active=True,
        )
        syrup_presentation_id = syrup_presentation.pk
        syrup_movement = InventoryMovement.objects.create(
            organization=self.organization,
            raw_material=legacy_syrup,
            quantity=Decimal("750.000000"),
            unit=self.ml,
            movement_type=InventoryMovement.MovementType.INITIAL,
            actor=None,
            actor_label="Carga inicial",
            source_reference="t14-initial:demo-jarabe:v1",
        )
        syrup_movement_snapshot = list(InventoryMovement.objects.filter(pk=syrup_movement.pk).values_list(
            "pk", "organization_id", "raw_material_id", "quantity", "unit_id",
            "movement_type", "source_reference", "actor_label",
        ))
        syrup_balance_before = stock_balance(organization=self.organization, material=legacy_syrup)
        materials_before = dict(RawMaterial.objects.filter(organization=self.organization).values_list("code", "pk"))
        presentations_before = list(CommercialPresentation.objects.filter(
            material__organization=self.organization
        ).order_by("pk").values_list("code", "pk", "material_id", "package_quantity", "package_unit_id"))
        # Simula una base de demostración creada con las etiquetas anteriores.
        RawMaterial.objects.filter(organization=self.organization, code="muestra-concentrado").update(
            name="Concentrado ficticio de muestra"
        )
        RawMaterial.objects.filter(organization=self.organization, code="muestra-esencia").update(
            name="Esencia ficticia de muestra"
        )
        CommercialPresentation.objects.filter(material__organization=self.organization, code="presentacion-070").update(
            name="Envase de muestra 0,7 L"
        )
        CommercialPresentation.objects.filter(material__organization=self.organization, code="presentacion-005").update(
            name="Envase de muestra 0,05 L"
        )
        call_command("seed_i1_catalog")
        self.client.force_login(self.responsable)
        response = self.client.get(reverse("catalog:material_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Concentrado de cítricos")
        self.assertContains(response, "700,000000 ml")
        self.assertContains(response, "Botella de 0,7 L")
        self.assertContains(response, "Esencia de vainilla")
        self.assertContains(response, "Frasco de 0,05 L")
        self.assertContains(response, "50,000000 ml")
        self.assertContains(response, "Barra Central")
        self.assertEqual(RawMaterial.objects.get(code="demo-jarabe").name, "Jarabe de vainilla")
        self.assertEqual(RawMaterial.objects.get(code="demo-jarabe").pk, legacy_syrup_id)
        renamed_syrup = RawMaterial.objects.get(pk=legacy_syrup_id)
        self.assertTrue(renamed_syrup.is_active)
        self.assertEqual(renamed_syrup.base_unit_id, self.ml.pk)
        syrup_presentation.refresh_from_db()
        self.assertEqual(syrup_presentation.pk, syrup_presentation_id)
        self.assertEqual(syrup_presentation.material_id, legacy_syrup_id)
        self.assertEqual(syrup_presentation.package_quantity, Decimal("0.5"))
        self.assertEqual(syrup_presentation.package_unit_id, self.liter.pk)
        self.assertTrue(syrup_presentation.is_active)
        self.assertEqual(
            list(InventoryMovement.objects.filter(pk=syrup_movement.pk).values_list(
                "pk", "organization_id", "raw_material_id", "quantity", "unit_id",
                "movement_type", "source_reference", "actor_label",
            )),
            syrup_movement_snapshot,
        )
        self.assertEqual(stock_balance(organization=self.organization, material=renamed_syrup), syrup_balance_before)

        # La etiqueta técnica anterior también se actualiza; un nombre personalizado
        # posterior se conserva y no se sobrescribe en ejecuciones repetidas.
        renamed_syrup.name = "demo-jarabe"
        renamed_syrup.save(update_fields=["name"])
        call_command("seed_i1_catalog", stdout=StringIO())
        renamed_syrup.refresh_from_db()
        self.assertEqual(renamed_syrup.name, "Jarabe de vainilla")
        renamed_syrup.name = "Sirope propio del estudiante"
        renamed_syrup.save(update_fields=["name"])
        call_command("seed_i1_catalog", stdout=StringIO())
        renamed_syrup.refresh_from_db()
        self.assertEqual(renamed_syrup.name, "Sirope propio del estudiante")
        self.assertNotContains(response, "fictici")
        self.assertEqual(
            dict(RawMaterial.objects.filter(organization=self.organization).values_list("code", "pk")),
            materials_before,
        )
        self.assertEqual(
            list(CommercialPresentation.objects.filter(material__organization=self.organization).order_by("pk").values_list(
                "code", "pk", "material_id", "package_quantity", "package_unit_id", "is_active",
            )),
            [(*row, True) for row in presentations_before],
        )
        self.assertEqual(RawMaterial.objects.filter(organization=self.organization).count(), 3)
        self.assertEqual(
            CommercialPresentation.objects.filter(material__organization=self.organization).count(), 3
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
        self.assertContains(response, "Concentrado de cítricos")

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

    def test_responsable_can_create_list_and_read_material(self):
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:material_create"),
            {"code": "sirope-demo", "name": "Sirope de agave", "base_unit": "ml"},
        )
        material = RawMaterial.objects.get(code="sirope-demo")
        self.assertRedirects(response, reverse("catalog:material_detail", args=[material.pk]))
        self.assertEqual(material.organization, self.organization)
        self.assertContains(self.client.get(reverse("catalog:material_list")), "Sirope de agave")
        self.assertContains(self.client.get(reverse("catalog:material_detail", args=[material.pk])), "Unidad base")

    def test_material_code_is_unique_per_organization(self):
        RawMaterial.objects.create(
            organization=self.organization, code="duplicado", name="Primera ficticia", base_unit=self.ml
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:material_create"),
            {"code": "duplicado", "name": "Segunda ficticia", "base_unit": "ml"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(RawMaterial.objects.filter(organization=self.organization, code="duplicado").count(), 1)

    def test_responsable_can_edit_material_but_base_unit_is_immutable(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="editar-demo", name="Nombre original", base_unit=self.ml
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:material_update", args=[material.pk]),
            {"code": "editar-demo", "name": "Nombre actualizado", "base_unit": "g"},
        )
        self.assertRedirects(response, reverse("catalog:material_detail", args=[material.pk]))
        material.refresh_from_db()
        self.assertEqual(material.name, "Nombre actualizado")
        self.assertEqual(material.base_unit, self.ml)

    def test_responsable_can_manage_presentations_with_exact_decimal_and_soft_delete(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="presentable", name="Materia ficticia", base_unit=self.ml
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:presentation_create", args=[material.pk]),
            {"code": "botella-700", "name": "Botella 700 ml", "package_quantity": "0.700000", "package_unit": "L"},
        )
        presentation = CommercialPresentation.objects.get(material=material, code="botella-700")
        self.assertRedirects(response, reverse("catalog:material_detail", args=[material.pk]))
        self.assertEqual(presentation.package_quantity, Decimal("0.700000"))
        response = self.client.post(
            reverse("catalog:presentation_update", args=[material.pk, presentation.pk]),
            {"code": "botella-700", "name": "Botella actualizada", "package_quantity": "0.7", "package_unit": "L"},
        )
        self.assertRedirects(response, reverse("catalog:material_detail", args=[material.pk]))
        presentation.refresh_from_db()
        self.assertEqual(presentation.package_quantity, Decimal("0.7"))
        self.assertContains(self.client.get(reverse("catalog:material_detail", args=[material.pk])), "700,000000 ml")
        response = self.client.post(
            reverse("catalog:presentation_deactivate", args=[material.pk, presentation.pk])
        )
        self.assertRedirects(response, reverse("catalog:material_detail", args=[material.pk]))
        presentation.refresh_from_db()
        self.assertFalse(presentation.is_active)
        self.assertTrue(CommercialPresentation.objects.filter(pk=presentation.pk).exists())

    def test_presentation_form_rejects_nonpositive_incompatible_and_excess_scale(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="validacion-demo", name="Materia de validación", base_unit=self.ml
        )
        self.client.force_login(self.responsable)
        url = reverse("catalog:presentation_create", args=[material.pk])
        for quantity in ("0", "-0.1", "0.7000009"):
            with self.subTest(quantity=quantity):
                response = self.client.post(
                    url,
                    {"code": "presentacion-invalida", "name": "Inválida", "package_quantity": quantity, "package_unit": "L"},
                )
                self.assertEqual(response.status_code, 200)
                self.assertFalse(CommercialPresentation.objects.filter(material=material).exists())
        response = self.client.post(
            url,
            {"code": "masa-incompatible", "name": "Unidad incompatible", "package_quantity": "1", "package_unit": "g"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CommercialPresentation.objects.filter(material=material).exists())

    def test_duplicate_presentation_code_rejected(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="codigo-demo", name="Materia código", base_unit=self.ml
        )
        CommercialPresentation.objects.create(
            material=material, code="duplicada", name="Primera", package_quantity=Decimal("1"), package_unit=self.ml
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:presentation_create", args=[material.pk]),
            {"code": "duplicada", "name": "Segunda", "package_quantity": "2", "package_unit": "ml"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CommercialPresentation.objects.filter(material=material, code="duplicada").count(), 1)

    def test_material_soft_delete_preserves_presentation_and_hides_material_from_list(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="baja-demo", name="Materia con historial", base_unit=self.ml
        )
        presentation = CommercialPresentation.objects.create(
            material=material, code="envase-demo", name="Envase histórico", package_quantity=Decimal("1"), package_unit=self.ml
        )
        self.client.force_login(self.responsable)
        response = self.client.post(reverse("catalog:material_deactivate", args=[material.pk]))
        self.assertRedirects(response, reverse("catalog:material_list"))
        material.refresh_from_db()
        self.assertFalse(material.is_active)
        self.assertTrue(CommercialPresentation.objects.filter(pk=presentation.pk).exists())
        self.assertNotContains(self.client.get(reverse("catalog:material_list")), "Materia con historial")
        self.assertContains(self.client.get(reverse("catalog:material_detail", args=[material.pk])), "Inactiva")

    def test_administration_remains_read_only_and_bartender_cannot_mutate(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="solo-lectura", name="Materia existente", base_unit=self.ml
        )
        create_url = reverse("catalog:material_create")
        detail_url = reverse("catalog:material_detail", args=[material.pk])
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(detail_url).status_code, 200)
        self.assertEqual(self.client.get(create_url).status_code, 403)
        self.assertEqual(self.client.post(reverse("catalog:material_deactivate", args=[material.pk])).status_code, 403)
        self.client.force_login(self.bartender)
        self.assertEqual(self.client.get(detail_url).status_code, 403)
        self.assertEqual(self.client.post(create_url, {"code": "no", "name": "No", "base_unit": "ml"}).status_code, 403)
        self.assertFalse(RawMaterial.objects.filter(code="no").exists())

    def test_cross_organization_material_and_presentation_ids_are_not_accessible(self):
        other = Organization.objects.create(code="otra-organizacion", display_name="Otra organización ficticia")
        foreign = RawMaterial.objects.create(
            organization=other, code="foreign", name="Materia de otra organización", base_unit=self.ml
        )
        presentation = CommercialPresentation.objects.create(
            material=foreign, code="foreign-pres", name="Presentación ajena", package_quantity=Decimal("1"), package_unit=self.ml
        )
        self.client.force_login(self.responsable)
        self.assertEqual(self.client.get(reverse("catalog:material_detail", args=[foreign.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("catalog:material_update", args=[foreign.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("catalog:material_deactivate", args=[foreign.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("catalog:presentation_deactivate", args=[foreign.pk, presentation.pk])).status_code,
            404,
        )
        foreign.refresh_from_db()
        presentation.refresh_from_db()
        self.assertTrue(foreign.is_active)
        self.assertTrue(presentation.is_active)

    def test_anonymous_cannot_open_material_mutation_form(self):
        response = self.client.get(reverse("catalog:material_create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_noncanonical_unit_cannot_be_a_material_base(self):
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:material_create"),
            {"code": "unidad-no-canonica", "name": "Unidad no canónica", "base_unit": "L"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(RawMaterial.objects.filter(code="unidad-no-canonica").exists())
        self.assertContains(response, "unidad canónica")
        with self.assertRaises(ValidationError) as error:
            RawMaterial.objects.create(
                organization=self.organization,
                code="modelo-no-canonico",
                name="Validación de modelo",
                base_unit=self.liter,
            )
        self.assertIn("base_unit", error.exception.message_dict)
        self.assertFalse(RawMaterial.objects.filter(code="modelo-no-canonico").exists())

    def test_unrepresentable_conversion_rejected_on_presentation_create(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="limite-alta", name="Materia límite alta", base_unit=self.ml
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:presentation_create", args=[material.pk]),
            {
                "code": "envase-excesivo",
                "name": "Cantidad ficticia fuera de rango",
                "package_quantity": "999999999999999999",
                "package_unit": "L",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CommercialPresentation.objects.filter(material=material).exists())
        self.assertContains(response, "no puede representarse exactamente")
        with self.assertRaises(ValidationError) as error:
            CommercialPresentation.objects.create(
                material=material,
                code="modelo-excesivo",
                name="Validación de conversión en modelo",
                package_quantity=Decimal("999999999999999999"),
                package_unit=self.liter,
            )
        self.assertIn("package_quantity", error.exception.message_dict)
        self.assertFalse(CommercialPresentation.objects.filter(material=material).exists())

    def test_unrepresentable_conversion_rejected_on_presentation_edit_without_breaking_reads(self):
        material = RawMaterial.objects.create(
            organization=self.organization, code="limite-edicion", name="Materia límite edición", base_unit=self.ml
        )
        presentation = CommercialPresentation.objects.create(
            material=material,
            code="envase-valido",
            name="Presentación válida",
            package_quantity=Decimal("0.7"),
            package_unit=self.liter,
        )
        self.client.force_login(self.responsable)
        response = self.client.post(
            reverse("catalog:presentation_update", args=[material.pk, presentation.pk]),
            {
                "code": "envase-valido",
                "name": "Intento no representable",
                "package_quantity": "999999999999999999",
                "package_unit": "L",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no puede representarse exactamente")
        presentation.refresh_from_db()
        self.assertEqual(presentation.name, "Presentación válida")
        self.assertEqual(presentation.package_quantity, Decimal("0.7"))
        self.assertEqual(presentation.package_unit, self.liter)
        self.assertEqual(self.client.get(reverse("catalog:material_detail", args=[material.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("catalog:material_list")).status_code, 200)

    def test_reads_remain_200_for_legacy_nonrepresentable_catalog_rows(self):
        tiny = RawMaterial.objects.create(
            organization=self.organization, code="legado-unidad", name="Unidad base histórica", base_unit=self.ml
        )
        CommercialPresentation.objects.create(
            material=tiny,
            code="micro-ml",
            name="Presentación microscópica",
            package_quantity=Decimal("0.000001"),
            package_unit=self.ml,
        )
        # Simulate a row persisted by the pre-fix version, bypassing model.save().
        # Reproduce un estado histórico ajeno al gestor público del catálogo.
        QuerySet(model=RawMaterial).filter(pk=tiny.pk).update(base_unit=self.liter)

        large = RawMaterial.objects.create(
            organization=self.organization, code="legado-rango", name="Cantidad histórica", base_unit=self.ml
        )
        presentation = CommercialPresentation.objects.create(
            material=large,
            code="large-liter",
            name="Presentación de rango normal inicialmente",
            package_quantity=Decimal("0.7"),
            package_unit=self.liter,
        )
        # Reproduce un estado histórico ajeno al gestor público del catálogo.
        QuerySet(model=CommercialPresentation).filter(pk=presentation.pk).update(
            package_quantity=Decimal("999999999999999999")
        )

        self.client.force_login(self.responsable)
        list_response = self.client.get(reverse("catalog:material_list"))
        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, "Equivalencia no disponible")
        for material in (tiny, large):
            detail_response = self.client.get(reverse("catalog:material_detail", args=[material.pk]))
            self.assertEqual(detail_response.status_code, 200)
            self.assertContains(detail_response, "Equivalencia no disponible")
