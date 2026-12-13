"""Evaluación interna durante el registro atómico de una preparación nueva."""
from decimal import Decimal, localcontext

from django.core.exceptions import ValidationError
from django.db import models

from apps.catalog.models import CommercialPresentation
from apps.inventory.services import stock_balance
from apps.preparations.models import _PREPARATION_REGISTRATION_ID
from apps.units.services import ARITHMETIC_PRECISION, MAX_ABSOLUTE_QUANTITY, convert_quantity
from .models import ReplenishmentAlert, ReplenishmentRequest, Status
from .services import _insert_request, _write_quantity


def _round_packages(deficit, package_size):
    with localcontext() as context:
        context.prec = ARITHMETIC_PRECISION
        count, remainder = divmod(deficit, package_size)
        quantity = (count + int(bool(remainder))) * package_size
    if quantity >= MAX_ABSOLUTE_QUANTITY:
        raise ValidationError("La reposición supera la cantidad representable.")
    return quantity


def evaluate_preparation(preparation, materials):
    if _PREPARATION_REGISTRATION_ID.get() != str(preparation.pk):
        raise ValidationError("La reposición requiere una preparación nueva en curso.")
    sources = preparation.consumptions.select_related("preparation").order_by("material_id", "ingredient_id")
    evaluated = set()
    for source in sources:
        if source.material_id not in evaluated:
            _evaluate(materials[source.material_id], source)
            evaluated.add(source.material_id)


def _evaluate(material, source):
    if not material.replenishment_presentation_id:
        return
    pack = CommercialPresentation.objects.select_for_update(of=("self",)).select_related(
        "package_unit", "material__base_unit"
    ).get(pk=material.replenishment_presentation_id)
    if material.replenishment_status != "Configurada":
        return
    balance = stock_balance(organization=source.preparation.organization, material=material)
    if balance >= material.minimum_stock:
        return

    requests = list(ReplenishmentRequest.objects.select_for_update().filter(
        organization_id=material.organization_id, material=material, status__in=[Status.PENDING, Status.APPROVED],
    ).order_by("pk"))
    approved = [request for request in requests if request.status == Status.APPROVED]
    pending = next((request for request in requests if request.status == Status.PENDING), None)
    with localcontext() as context:
        context.prec = ARITHMETIC_PRECISION
        authorized = sum((request.suggested_quantity for request in approved), Decimal(0))
        deficit = material.target_stock - balance - authorized
    if deficit <= 0:
        return
    if pending:
        quantity = _round_packages(deficit, pending.base_quantity_per_package)
        if quantity != pending.suggested_quantity:
            _write_quantity(pending, source, quantity, None)
    else:
        package_size = convert_quantity(pack.package_quantity, pack.package_unit, material.base_unit)
        quantity = _round_packages(deficit, package_size)
    if approved:
        reference = max(approved, key=lambda request: (request.reviewed_at, request.pk))
        alert = ReplenishmentAlert(approved_request=reference, consumption=source, additional_quantity=quantity)
        models.Model.save(alert, force_insert=True)
    elif pending is None:
        _insert_request(pack, source, quantity, None)
