"""Carga un stock inicial ficticio, repetible y protegido frente a duplicados."""
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Organization
from apps.catalog.models import RawMaterial

from apps.inventory.models import InventoryMovement


class Command(BaseCommand):
    help = "Registra movimientos iniciales ficticios de forma idempotente para i1-demo."

    def add_arguments(self, parser):
        parser.add_argument("--organization-code", default=settings.I1_DEMO_ORGANIZATION_CODE)

    @transaction.atomic
    def handle(self, *args, **options):
        code = options["organization_code"]
        if code != settings.I1_DEMO_ORGANIZATION_CODE:
            raise CommandError("La carga ficticia solo se permite para la organización académica de demostración configurada.")
        try:
            organization = Organization.objects.get(code=code, is_active=True)
        except Organization.DoesNotExist as exc:
            raise CommandError("Ejecute primero migrate, seed_i1_demo y seed_i1_catalog.") from exc

        samples = (
            ("muestra-concentrado", Decimal("2000.000000"), "t14-initial:muestra-concentrado:v1"),
            ("muestra-esencia", Decimal("500.000000"), "t14-initial:muestra-esencia:v1"),
        )
        for material_code, quantity, reference in samples:
            try:
                material = RawMaterial.objects.get(
                    organization=organization, code=material_code, is_active=True
                )
            except RawMaterial.DoesNotExist as exc:
                raise CommandError(f"Falta la materia prima ficticia activa {material_code}; ejecute seed_i1_catalog.") from exc
            movement, created = InventoryMovement.objects.get_or_create(
                organization=organization,
                source_reference=reference,
                defaults={
                    "raw_material": material,
                    "quantity": quantity,
                    "unit_id": material.base_unit_id,
                    "movement_type": InventoryMovement.MovementType.INITIAL,
                    "actor": None,
                    "actor_label": "Carga inicial ficticia (comando de gestión)",
                },
            )
            if not created and (
                movement.raw_material_id != material.pk
                or movement.quantity != quantity
                or movement.unit_id != material.base_unit_id
                or movement.movement_type != InventoryMovement.MovementType.INITIAL
            ):
                raise CommandError(f"La referencia {reference} ya existe con datos diferentes; no se modificó.")
            self.stdout.write(f"{'Creado' if created else 'Ya existía'} {reference}: {quantity} {material.base_unit_id}.")

        self.stdout.write(self.style.SUCCESS("Carga inicial ficticia verificada; no se duplicaron referencias existentes."))
