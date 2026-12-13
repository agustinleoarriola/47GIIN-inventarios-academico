from decimal import Decimal, localcontext

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.shortcuts import get_object_or_404

from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.inventory.services import stock_balance
from apps.units.services import ARITHMETIC_PRECISION, convert_quantity
from .automatic import _round_packages
from .models import AlertReview, ReplenishmentAlert, ReplenishmentRequest, Status
from .services import _authorize, _insert_request


def _separate_request(material, alert, actor):
    if material.replenishment_status != "Configurada":
        raise ValidationError("La configuración de reposición está suspendida o incompleta.")
    pack = CommercialPresentation.objects.select_for_update(of=("self",)).select_related(
        "package_unit", "material__base_unit"
    ).get(pk=material.replenishment_presentation_id)
    requests = list(ReplenishmentRequest.objects.select_for_update().filter(
        material=material, status__in=[Status.PENDING, Status.APPROVED],
    ).order_by("pk"))
    if any(row.status == Status.PENDING for row in requests):
        raise ValidationError("Ya existe una solicitud pendiente para esta materia.")
    balance = stock_balance(organization=material.organization, material=material)
    with localcontext() as context:
        context.prec = ARITHMETIC_PRECISION
        deficit = material.target_stock - balance - sum((row.suggested_quantity for row in requests), Decimal(0))
    if balance >= material.minimum_stock or deficit <= 0:
        raise ValidationError("La necesidad ya está cubierta.")
    size = convert_quantity(pack.package_quantity, pack.package_unit, material.base_unit)
    quantity = _round_packages(deficit, size)
    if quantity > alert.additional_quantity:
        raise ValidationError("La necesidad supera la cantidad indicada por esta alerta.")
    return _insert_request(pack, alert.consumption, quantity, actor)


@transaction.atomic
def review_alert(*, organization_id, alert_id, actor, decision):
    _authorize(organization_id, actor)
    alert = get_object_or_404(ReplenishmentAlert, pk=alert_id, approved_request__organization_id=organization_id)
    material = RawMaterial.objects.select_for_update().get(pk=alert.approved_request.material_id)
    if AlertReview.objects.filter(alert=alert).exists():
        return
    if decision not in ("acknowledge", "separate"):
        raise ValidationError("Decisión de revisión desconocida.")
    separate = _separate_request(material, alert, actor) if decision == "separate" else None
    review = AlertReview(alert=alert, reviewer=actor, separate_request=separate)
    models.Model.save(review, force_insert=True)
