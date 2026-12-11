from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase

from apps.access.models import Organization
from apps.units.models import Unit
from apps.units.services import convert_quantity
from .models import CommercialPresentation, RawMaterial, Supplier


class SupplierMigrationTests(TestCase):
    def test_existing_presentation_survives_without_supplier(self):
        executor = MigrationExecutor(connection)
        executor.migrate([("catalog", "0001_initial")])
        historical = executor.loader.project_state([("catalog", "0001_initial")]).apps
        old_material = historical.get_model("catalog", "RawMaterial")
        old_presentation = historical.get_model("catalog", "CommercialPresentation")
        org = Organization.objects.create(code="molino", display_name="Barra del Molino")
        unit = Unit.objects.get(code="ml")
        material = old_material.objects.create(organization_id=org.pk, code="limon", name="Zumo de limón", base_unit_id=unit.pk)
        presentation = old_presentation.objects.create(
            material=material, code="botella", name="Botella de limón", package_quantity=500, package_unit_id=unit.pk
        )
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        before = old_presentation.objects.values().get(pk=presentation.pk)
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        self.assertEqual(CommercialPresentation.objects.values(*before).get(pk=presentation.pk), before)
        self.assertEqual(RawMaterial.objects.get(pk=material.pk).organization_id, org.pk)
        restored = CommercialPresentation.objects.get(pk=presentation.pk)
        self.assertIsNone(restored.supplier_id)
        self.assertIsNone(restored.material.minimum_stock)
        self.assertIsNone(restored.material.target_stock)
        self.assertIsNone(restored.material.replenishment_presentation_id)
        self.assertEqual(convert_quantity(restored.package_quantity, restored.package_unit, restored.material.base_unit), 500)
        self.assertFalse(Supplier.objects.exists())
