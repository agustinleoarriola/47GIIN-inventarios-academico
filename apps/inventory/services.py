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


def record_preparation_consumption(*, preparation, ingredient):
    """Crea en una sola transacción el movimiento y su snapshot para una preparación real."""
    from decimal import Decimal
    from django.db import transaction
    from apps.preparations.models import Preparation, PreparationConsumption
    from apps.preparations.models import _PREPARATION_REGISTRATION_ID
    from apps.recipes.models import RecipeIngredient
    from .models import preparation_consumption_write_context
    from apps.units.exceptions import UnitConversionError
    from apps.units.services import convert_quantity

    if _PREPARATION_REGISTRATION_ID.get() != str(preparation.pk):
        raise ValidationError("Los consumos solo se crean durante register_preparation(); no se pueden añadir después.")
    with transaction.atomic():
        prep = Preparation.objects.select_related("organization", "recipe", "actor").filter(pk=preparation.pk).first()
        line = RecipeIngredient.objects.select_related("raw_material__base_unit", "unit", "recipe").filter(
            pk=ingredient.pk, is_active=True
        ).first()
        if not prep or not line or not prep.recipe.is_active:
            raise ValidationError("Se requiere una preparación y un ingrediente activos y persistidos.")
        organization, actor, material = prep.organization, prep.actor, line.raw_material
        if (line.recipe_id != prep.recipe_id or prep.organization_id != prep.recipe.organization_id or
                material.organization_id != prep.organization_id or not material.is_active):
            raise ValidationError("La preparación, receta, ingrediente y materia prima no corresponden a la misma organización activa.")
        if not OrganizationMembership.objects.filter(
            organization=organization, organization__is_active=True,
            user=actor, user__is_active=True, is_active=True,
            profile=OrganizationMembership.Profile.BARTENDER,
        ).exists():
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied("Se requiere una membresía activa de Bartender para registrar la preparación.")
        try:
            per_unit = convert_quantity(line.quantity, line.unit, material.base_unit)
            quantity = convert_quantity(per_unit * Decimal(prep.produced_quantity), material.base_unit, material.base_unit)
        except (UnitConversionError, TypeError, ValueError) as exc:
            raise ValidationError(f"El consumo no es representable exactamente: {exc}") from exc
        snapshot = PreparationConsumption(
            preparation=prep, ingredient=line, material=material,
            recipe_quantity=line.quantity, recipe_unit=line.unit,
            consumed_quantity=quantity, base_unit=material.base_unit,
        )
        import uuid
        snapshot.pk = uuid.uuid4()
        reference = f"prep:{prep.pk}:line:{snapshot.pk}:ingredient:{line.pk}"
        with preparation_consumption_write_context():
            movement = InventoryMovement.objects.create(
                organization=organization, raw_material=material,
                quantity=-quantity, unit=material.base_unit,
                movement_type=InventoryMovement.MovementType.CONSUMPTION,
                actor=actor, actor_label=actor.get_username(), source_reference=reference,
            )
        snapshot.movement = movement
        snapshot.save()
        return movement
