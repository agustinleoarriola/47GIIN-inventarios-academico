"""Registro atómico, idempotente y con control de existencias."""
from decimal import Decimal
import hashlib
import json
import uuid
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from apps.access.models import OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.inventory.models import InventoryMovement
from apps.inventory.services import stock_balance
from apps.inventory.services import record_preparation_consumption
from apps.recipes.models import Recipe, RecipeIngredient
from apps.replenishment.automatic import evaluate_preparation
from apps.units.models import Unit
from apps.units.exceptions import UnitConversionError
from apps.units.services import convert_quantity
from .models import (
    Preparation, PreparationRequest, _PREPARATION_REGISTRATION_ID,
    _PREPARATION_REQUEST_WRITE_ID,
)


@transaction.atomic
def register_preparation(*, organization, recipe_id, produced_quantity, actor, idempotency_key):
    authorized = OrganizationMembership.objects.filter(
        organization=organization, organization__is_active=True,
        user=actor, user__is_active=True, is_active=True,
        profile=OrganizationMembership.Profile.BARTENDER,
    ).exists()
    if not authorized:
        raise PermissionDenied("Se requiere membresía activa de Bartender en esta organización.")
    try:
        batches = int(produced_quantity)
    except (TypeError, ValueError):
        raise ValidationError({"produced_quantity": "Indique una cantidad entera positiva."})
    if str(batches) != str(produced_quantity).strip() or batches <= 0:
        raise ValidationError({"produced_quantity": "La cantidad preparada debe ser un entero positivo."})
    key = str(idempotency_key or "").strip()
    if not key or len(key) > 128:
        raise ValidationError({"idempotency_key": "La clave de solicitud es obligatoria y no puede superar 128 caracteres."})
    recipe_id = getattr(recipe_id, "pk", recipe_id)
    try:
        recipe_id = int(recipe_id)
    except (TypeError, ValueError):
        raise ValidationError({"recipe": "La receta indicada no es válida."})
    fingerprint = hashlib.sha256(json.dumps(
        {"organization": organization.pk, "actor": actor.pk, "recipe": recipe_id, "quantity": batches},
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()

    request_context = f"{organization.pk}:{key}"
    request_token = _PREPARATION_REQUEST_WRITE_ID.set(request_context)
    prep_token = None
    try:
        try:
            # Savepoint lets a concurrent duplicate hit the unique constraint
            # without poisoning the surrounding transaction.
            with transaction.atomic():
                request = PreparationRequest(
                    organization=organization, actor=actor, idempotency_key=key,
                    request_fingerprint=fingerprint,
                )
                request.save(force_insert=True)
        except (IntegrityError, ValidationError):
            request = PreparationRequest.objects.select_related("preparation").filter(
                organization=organization, idempotency_key=key,
            ).first()
            if request is None:
                raise
            if request.request_fingerprint != fingerprint:
                raise ValidationError({"idempotency_key": "Esta clave ya fue utilizada con datos diferentes."})
            if request.preparation_id is None:
                raise ValidationError("La solicitud está incompleta; no se ha repetido ninguna operación.")
            return request.preparation

        # Lock parent recipe, then component rows, then all affected material
        # rows in ascending primary-key order. Stock is read only after locks.
        recipe = Recipe.objects.select_for_update().filter(
            organization=organization, is_active=True, pk=recipe_id,
        ).first()
        if recipe is None:
            raise ValidationError("La receta no existe, está inactiva o pertenece a otra organización.")
        ingredients = list(RecipeIngredient.objects.select_for_update().filter(
            recipe=recipe, is_active=True,
        ).order_by("raw_material_id", "pk"))
        if not ingredients:
            raise ValidationError("No se puede registrar una preparación sin ingredientes.")
        material_ids = sorted({line.raw_material_id for line in ingredients})
        materials = {
            material.pk: material for material in RawMaterial.objects.select_for_update().filter(
                organization=organization, pk__in=material_ids,
            ).order_by("pk")
        }
        if set(materials) != set(material_ids):
            raise ValidationError("La receta contiene una materia prima ajena a la organización.")

        required_by_material = {}
        calculated = []
        for ingredient in ingredients:
            material = materials[ingredient.raw_material_id]
            if not material.is_active:
                raise ValidationError("La receta contiene una materia prima inactiva.")
            unit = Unit.objects.filter(pk=ingredient.unit_id).first()
            base_unit = Unit.objects.filter(pk=material.base_unit_id, is_base=True).first()
            if unit is None or base_unit is None:
                raise ValidationError("La receta o materia prima tiene una unidad inválida.")
            try:
                per_unit = convert_quantity(ingredient.quantity, unit, base_unit)
                total = convert_quantity(per_unit * Decimal(batches), base_unit, base_unit)
            except (UnitConversionError, TypeError, ValueError) as exc:
                raise ValidationError(f"El consumo no es representable exactamente: {exc}") from exc
            required_by_material[material.pk] = required_by_material.get(material.pk, Decimal("0")) + total
            calculated.append((ingredient, total))

        for material_id in material_ids:
            material = materials[material_id]
            available = stock_balance(organization=organization, material=material)
            required = required_by_material[material_id]
            if available < required:
                raise ValidationError(
                    f"Existencias insuficientes para {material.name}: disponibles {available} {material.base_unit}, requeridas {required}."
                )

        preparation = Preparation(
            id=uuid.uuid4(), organization=organization, recipe=recipe,
            produced_quantity=batches, actor=actor,
        )
        prep_token = _PREPARATION_REGISTRATION_ID.set(str(preparation.pk))
        preparation.full_clean()
        preparation.save()
        for ingredient, quantity in calculated:
            record_preparation_consumption(
                preparation=preparation, ingredient=ingredient,
            )
        evaluate_preparation(preparation, materials)
        request.preparation = preparation
        request.save(update_fields=["preparation"])
    finally:
        if prep_token is not None:
            _PREPARATION_REGISTRATION_ID.reset(prep_token)
        _PREPARATION_REQUEST_WRITE_ID.reset(request_token)
    return Preparation.objects.prefetch_related("consumptions__material", "consumptions__base_unit", "consumptions__movement").get(pk=preparation.pk)
