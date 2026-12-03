"""Registro atómico de preparaciones y consumos."""
from decimal import Decimal
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from apps.access.models import OrganizationMembership
from apps.inventory.services import record_preparation_consumption
from apps.recipes.models import Recipe, RecipeIngredient
from apps.units.exceptions import UnitConversionError
from apps.units.services import convert_quantity
from .models import Preparation, PreparationConsumption


@transaction.atomic
def register_preparation(*, organization, recipe_id, produced_quantity, actor):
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
    recipe = Recipe.objects.filter(organization=organization, is_active=True, pk=recipe_id).first()
    if recipe is None:
        raise ValidationError("La receta no existe, está inactiva o pertenece a otra organización.")
    ingredients = list(RecipeIngredient.objects.filter(recipe=recipe).select_related("raw_material__base_unit", "unit").order_by("raw_material_id"))
    if not ingredients:
        raise ValidationError("No se puede registrar una preparación sin ingredientes.")
    calculated = []
    for ingredient in ingredients:
        material = ingredient.raw_material
        if not material.is_active or material.organization_id != organization.pk:
            raise ValidationError("La receta contiene una materia prima inactiva o ajena a la organización.")
        try:
            per_unit = convert_quantity(ingredient.quantity, ingredient.unit, material.base_unit)
            total = convert_quantity(per_unit * Decimal(batches), material.base_unit, material.base_unit)
        except (UnitConversionError, TypeError, ValueError) as exc:
            raise ValidationError(f"El consumo no es representable exactamente: {exc}") from exc
        calculated.append((ingredient, total))
    preparation = Preparation(organization=organization, recipe=recipe, produced_quantity=batches, actor=actor)
    preparation.full_clean(); preparation.save()
    for ingredient, quantity in calculated:
        line = PreparationConsumption(
            preparation=preparation, ingredient=ingredient,
            material=ingredient.raw_material, recipe_quantity=ingredient.quantity,
            recipe_unit=ingredient.unit, consumed_quantity=quantity,
            base_unit=ingredient.raw_material.base_unit,
        )
        line.full_clean(exclude=("movement",))
        movement = record_preparation_consumption(
            organization=organization, material=ingredient.raw_material,
            actor=actor, quantity=quantity,
            source_reference=f"prep:{preparation.pk}:line:{line.pk}",
        )
        # UUID del snapshot identifica la línea incluso antes de persistirla.
        line.movement = movement
        line.save()
    return Preparation.objects.prefetch_related("consumptions__material", "consumptions__base_unit", "consumptions__movement").get(pk=preparation.pk)
