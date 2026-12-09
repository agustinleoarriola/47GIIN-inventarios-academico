"""Compatibilidad de la migración T18 con datos ya persistidos de I1/I2."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from apps.catalog.models import RawMaterial
from apps.inventory.models import InventoryMovement
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.models import Unit

from .models import Organization, OrganizationMembership


class T18MigrationCompatibilityTests(TransactionTestCase):
    reset_sequences = True

    def test_permission_metadata_migration_preserves_existing_i1_i2_rows(self):
        organization = Organization.objects.create(
            code="migration-i1-i2", display_name="Organización previa a T18"
        )
        user = get_user_model().objects.create_user(
            username="migration_existing_member", password="test-only"
        )
        membership = OrganizationMembership.objects.create(
            organization=organization,
            user=user,
            profile=OrganizationMembership.Profile.RESPONSABLE,
        )
        ml = Unit.objects.get(code="ml")
        material = RawMaterial.objects.create(
            organization=organization,
            code="migration-material",
            name="Concentrado de cítricos",
            base_unit=ml,
        )
        recipe = Recipe.objects.create(
            organization=organization,
            code="migration-recipe",
            name="Cóctel de prueba",
        )
        ingredient = RecipeIngredient.objects.create(
            recipe=recipe,
            raw_material=material,
            quantity=Decimal("20"),
            unit=ml,
        )
        movement = InventoryMovement.objects.create(
            organization=organization,
            raw_material=material,
            quantity=Decimal("500"),
            unit=ml,
            movement_type=InventoryMovement.MovementType.INITIAL,
            actor=None,
            actor_label="Carga inicial",
            source_reference="t14-initial:migration-i1-i2:v1",
        )

        snapshot = {
            "organization": (organization.pk, organization.code, organization.display_name),
            "membership": (membership.pk, membership.organization_id, membership.user_id, membership.profile),
            "material": (material.pk, material.organization_id, material.code, material.base_unit_id),
            "recipe": (recipe.pk, recipe.organization_id, recipe.code),
            "ingredient": (ingredient.pk, ingredient.recipe_id, ingredient.raw_material_id, ingredient.quantity),
            "movement": (
                movement.pk, movement.organization_id, movement.raw_material_id,
                movement.quantity, movement.unit_id, movement.source_reference,
            ),
        }

        executor = MigrationExecutor(connection)
        access_before_t18 = [("access", "0001_initial")]
        targets = [node for node in executor.loader.graph.leaf_nodes() if node[0] != "access"]
        targets.extend(access_before_t18)
        try:
            executor.migrate(targets)
            MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
        finally:
            # Keep the test database at the current graph even if an assertion fails.
            latest = MigrationExecutor(connection)
            latest.migrate(latest.loader.graph.leaf_nodes())

        organization.refresh_from_db()
        membership.refresh_from_db()
        material.refresh_from_db()
        recipe.refresh_from_db()
        ingredient.refresh_from_db()
        movement.refresh_from_db()
        after = {
            "organization": (organization.pk, organization.code, organization.display_name),
            "membership": (membership.pk, membership.organization_id, membership.user_id, membership.profile),
            "material": (material.pk, material.organization_id, material.code, material.base_unit_id),
            "recipe": (recipe.pk, recipe.organization_id, recipe.code),
            "ingredient": (ingredient.pk, ingredient.recipe_id, ingredient.raw_material_id, ingredient.quantity),
            "movement": (
                movement.pk, movement.organization_id, movement.raw_material_id,
                movement.quantity, movement.unit_id, movement.source_reference,
            ),
        }
        self.assertEqual(after, snapshot)
