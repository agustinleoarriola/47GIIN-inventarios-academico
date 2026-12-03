"""Servicios de escritura autorizada y consulta del saldo derivado."""
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Sum

from apps.access.models import OrganizationMembership
from apps.units.models import Unit

from .models import InventoryMovement


def record_movement(*, organization, material, actor, quantity, movement_type, source_reference):
    """Registra un movimiento por solicitud de un Responsable activo.

    El mecanismo inicial automatizado se realiza mediante un comando de gestión
    controlado y no expone una ruta HTTP de escritura.
    """
    if not OrganizationMembership.objects.filter(
        organization=organization,
        organization__is_active=True,
        user=actor,
        user__is_active=True,
        is_active=True,
        profile=OrganizationMembership.Profile.RESPONSABLE,
    ).exists():
        raise PermissionDenied("Se requiere una membresía activa de Responsable de barra.")
    return InventoryMovement.objects.create(
        organization=organization,
        raw_material=material,
        quantity=quantity,
        unit_id=material.base_unit_id,
        movement_type=movement_type,
        actor=actor,
        actor_label=actor.get_username(),
        source_reference=source_reference,
    )


def stock_balance(*, organization, material):
    """Devuelve el saldo como suma Decimal del libro, nunca como copia persistida."""
    persisted_material = (
        type(material).objects.filter(pk=material.pk)
        .values("organization_id", "base_unit_id", "base_unit__is_base")
        .first()
    )
    if persisted_material is None or persisted_material["organization_id"] != organization.pk:
        raise ValidationError("La materia prima debe pertenecer a la organización consultada.")
    if not Unit.objects.filter(pk=persisted_material["base_unit_id"], is_base=True).exists():
        raise ValidationError("La materia prima no tiene una unidad base canónica válida.")
    historical = InventoryMovement.objects.filter(
        organization=organization, raw_material=material
    )
    if historical.exclude(unit_id=persisted_material["base_unit_id"]).exists():
        raise ValidationError(
            "El historial contiene movimientos cuya unidad no coincide con la unidad base persistida; "
            "no se puede calcular un saldo dimensionalmente consistente."
        )
    value = historical.aggregate(total=Sum("quantity"))["total"]
    return value if value is not None else Decimal("0.000000")
