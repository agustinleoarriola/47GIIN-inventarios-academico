"""Mantener la identidad compuesta también cuando cambia una fila referenciada."""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("replenishment", "0002_request_audit")]
    operations = [migrations.RunSQL(
        sql="""
        ALTER TABLE catalog_rawmaterial ADD CONSTRAINT material_catalog_identity
            UNIQUE (id, organization_id, base_unit_id);
        ALTER TABLE catalog_commercialpresentation ADD CONSTRAINT presentation_catalog_identity
            UNIQUE (id, material_id);
        ALTER TABLE replenishment_replenishmentrequest
            ADD CONSTRAINT request_material_identity FOREIGN KEY (material_id, organization_id, base_unit_id)
                REFERENCES catalog_rawmaterial (id, organization_id, base_unit_id),
            ADD CONSTRAINT request_presentation_identity FOREIGN KEY (presentation_id, material_id)
                REFERENCES catalog_commercialpresentation (id, material_id);
        """,
        reverse_sql="""
        ALTER TABLE replenishment_replenishmentrequest
            DROP CONSTRAINT request_presentation_identity, DROP CONSTRAINT request_material_identity;
        ALTER TABLE catalog_commercialpresentation DROP CONSTRAINT presentation_catalog_identity;
        ALTER TABLE catalog_rawmaterial DROP CONSTRAINT material_catalog_identity;
        """,
    )]
