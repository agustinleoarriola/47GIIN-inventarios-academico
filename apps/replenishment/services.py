"""Operaciones explícitas del modelo de reposición. Cada escritura incluye su evento."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models, transaction
from django.utils import timezone

from apps.access.models import OrganizationMembership
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.preparations.models import PreparationConsumption
from apps.units.services import convert_quantity
from .models import Authorship, ReplenishmentRequest, RequestEvent, Status


def _authorize(organization_id, actor):
    if not OrganizationMembership.objects.filter(
        organization_id=organization_id, organization__is_active=True, user=actor,
        user__is_active=True, is_active=True, profile=OrganizationMembership.Profile.RESPONSABLE,
    ).exists():
        raise PermissionDenied("Se requiere un Responsable activo de la organización.")


def _source(consumption_id, organization_id, material_id, unit_id):
    try:
        return PreparationConsumption.objects.select_related("preparation").get(
            pk=consumption_id, material_id=material_id, base_unit_id=unit_id,
            preparation__organization_id=organization_id, movement__organization_id=organization_id,
            movement__raw_material_id=material_id, movement__unit_id=unit_id,
            movement__movement_type="consumption",
        )
    except PreparationConsumption.DoesNotExist as exc:
        raise ValidationError("El consumo y su movimiento deben corresponder a la solicitud.") from exc


def _event(request, kind, actor, date, old_quantity=None, old_status="", consumption=None):
    event = RequestEvent(request=request, version=request.version, kind=kind, actor=actor,
                         authorship=Authorship.SYSTEM if actor is None else Authorship.USER, occurred_at=date,
                         previous_quantity=old_quantity, new_quantity=request.suggested_quantity,
                         previous_status=old_status, new_status=request.status, consumption=consumption)
    models.Model.save(event, force_insert=True)


@transaction.atomic
def create_request(*, organization_id, material_id, presentation_id, quantity, consumption_id, actor):
    _authorize(organization_id, actor)
    if not RawMaterial.objects.select_for_update().filter(pk=material_id, organization_id=organization_id).first():
        raise ValidationError("Materia prima no disponible en esta organización.")
    try:
        pack = CommercialPresentation.objects.select_for_update(of=("self",)).select_related("material__base_unit", "package_unit").get(
            pk=presentation_id, material_id=material_id, material__organization_id=organization_id,
            material__is_active=True, is_active=True,
        )
    except CommercialPresentation.DoesNotExist as exc:
        raise ValidationError("Presentación no disponible para esta materia y organización.") from exc
    source = _source(consumption_id, organization_id, material_id, pack.material.base_unit_id)
    return _insert_request(pack, source, quantity, actor)


def _insert_request(pack, source, quantity, actor):
    request = ReplenishmentRequest(
        organization_id=pack.material.organization_id, material_id=pack.material_id, base_unit=pack.material.base_unit,
        presentation=pack, presentation_code=pack.code, presentation_name=pack.name,
        package_quantity=pack.package_quantity, package_unit=pack.package_unit,
        base_quantity_per_package=convert_quantity(pack.package_quantity, pack.package_unit, pack.material.base_unit),
        authorship=Authorship.SYSTEM if actor is None else Authorship.USER,
        suggested_quantity=quantity, origin_at=source.preparation.occurred_at, created_by=actor,
    )
    request.clean_fields(exclude=["created_at", "reviewed_at", "reviewed_by", "created_by"])
    models.Model.save(request, force_insert=True)
    _event(request, RequestEvent.Kind.CREATED, actor, request.created_at, consumption=source)
    return request


def _pending(organization_id, request_id, actor):
    _authorize(organization_id, actor)
    request = ReplenishmentRequest.objects.select_for_update().get(pk=request_id, organization_id=organization_id)
    if request.status != Status.PENDING:
        raise ValidationError("La solicitud ya es terminal.")
    return request


@transaction.atomic
def change_quantity(*, organization_id, request_id, quantity, consumption_id, actor):
    request = _pending(organization_id, request_id, actor)
    source = _source(consumption_id, organization_id, request.material_id, request.base_unit_id)
    return _write_quantity(request, source, quantity, actor)


def _write_quantity(request, source, quantity, actor):
    old = request.suggested_quantity
    request.suggested_quantity = request._meta.get_field("suggested_quantity").clean(quantity, request)
    if request.suggested_quantity == old:
        raise ValidationError("La cantidad debe cambiar.")
    request.version += 1
    models.Model.save(request, update_fields=["version", "suggested_quantity"])
    _event(request, RequestEvent.Kind.QUANTITY, actor, timezone.now(), old, request.status, source)
    return request


@transaction.atomic
def review_request(*, organization_id, request_id, status, actor):
    request = _pending(organization_id, request_id, actor)
    if status not in (Status.APPROVED, Status.REJECTED):
        raise ValidationError("Selecciona Aprobada o Rechazada.")
    request.status = status
    request.reviewed_by = actor
    request.reviewed_at = timezone.now()
    request.version += 1
    models.Model.save(request, update_fields=["version", "status", "reviewed_by", "reviewed_at"])
    _event(request, RequestEvent.Kind.REVIEW, actor, request.reviewed_at, request.suggested_quantity, Status.PENDING)
    return request
