from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase

from apps.access.models import Organization
from apps.units.models import Unit
from .models import CommercialPresentation, RawMaterial, Supplier


class SupplierMigrationTests(TestCase):
    def test_existing_presentation_survives_without_supplier(self):
        executor = MigrationExecutor(connection)
        executor.migrate([("catalog", "0001_initial")])
        org = Organization.objects.create(code="molino", display_name="Barra del Molino")
        unit = Unit.objects.get(code="ml")
        material = RawMaterial.objects.create(organization=org, code="limon", name="Zumo de limón", base_unit=unit)
        presentation = CommercialPresentation.objects.create(
            material=material, code="botella", name="Botella de limón", package_quantity=500, package_unit=unit
        )
        before = CommercialPresentation.objects.values().get(pk=presentation.pk)
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        self.assertEqual(CommercialPresentation.objects.values().get(pk=presentation.pk), before)
        self.assertEqual(RawMaterial.objects.get(pk=material.pk).organization_id, org.pk)
        self.assertFalse(Supplier.objects.exists())
