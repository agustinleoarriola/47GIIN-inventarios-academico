from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import connection, transaction
from django.shortcuts import render
from django.views.decorators.http import require_safe

from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.replenishment.models import ReplenishmentRequest, Status
from .models import InventoryMovement
from .services import stock_balance

READ_PROFILES = (OrganizationMembership.Profile.RESPONSABLE, OrganizationMembership.Profile.ADMINISTRACION)
REPORT_ZONE = ZoneInfo("Europe/Madrid")

def _parse_report_date(value, label):
    if not value:
        return None, []
    try:
        return datetime.strptime(value, "%Y-%m-%d").date(), []
    except (TypeError, ValueError, OverflowError):
        return None, [f"La fecha {label} no es válida."]


def _report_period_bounds(start_value, end_value):
    start_date, start_errors = _parse_report_date(start_value, "inicial")
    end_date, end_errors = _parse_report_date(end_value, "final")
    errors = start_errors + end_errors
    if start_date and end_date and start_date > end_date:
        errors.append("La fecha inicial no puede ser posterior a la final.")
    if errors:
        return None, None, errors

    start = datetime.combine(start_date, time.min, tzinfo=REPORT_ZONE) if start_date else None
    try:
        exclusive_end = end_date + timedelta(days=1) if end_date else None
    except OverflowError:
        return None, None, ["La fecha final no es válida."]
    end = datetime.combine(exclusive_end, time.min, tzinfo=REPORT_ZONE) if exclusive_end else None
    return start, end, []


@login_required
@require_safe
def movement_report(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READ_PROFILES)
    material_id = request.GET.get("material", "").strip()
    start_value = request.GET.get("desde", "").strip()
    end_value = request.GET.get("hasta", "").strip()
    materials = RawMaterial.objects.filter(organization=member.organization).order_by("name", "pk")
    movements = InventoryMovement.objects.filter(
        organization=member.organization
    ).select_related("raw_material", "unit", "actor")
    selected = None

    if material_id:
        try:
            selected = materials.filter(pk=int(material_id)).first()
        except (TypeError, ValueError):
            selected = None
        if selected is None:
            raise PermissionDenied
        movements = movements.filter(raw_material=selected)

    start, end, errors = _report_period_bounds(start_value, end_value)
    context = {
        "organization": member.organization,
        "materials": materials,
        "selected": selected,
        "desde": start_value,
        "hasta": end_value,
        "movements": [],
        "errors": errors,
    }
    if errors:
        return render(request, "inventory/movement_report.html", context, status=400)

    if start:
        movements = movements.filter(occurred_at__gte=start)
    if end:
        movements = movements.filter(occurred_at__lt=end)
    context["movements"] = movements.order_by("-occurred_at", "-pk")
    return render(request, "inventory/movement_report.html", context)


def _low_stock_rows(organization):
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        rows = []
        materials = RawMaterial.objects.filter(organization=organization, is_active=True).select_related("base_unit").order_by("name", "pk")
        for material in materials:
            if material.replenishment_status != "Configurada":
                continue
            balance = stock_balance(organization=organization, material=material)
            if balance >= material.minimum_stock:
                continue
            related = None
            for status in (Status.PENDING, Status.APPROVED, Status.REJECTED):
                related = ReplenishmentRequest.objects.filter(organization=organization, material=material, status=status).order_by("-created_at", "-pk").first()
                if related:
                    break
            rows.append({"material": material, "balance": balance, "request": related})
    return rows

@login_required
@require_safe
def low_stock_report(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READ_PROFILES)
    rows = _low_stock_rows(member.organization)
    return render(request, "inventory/low_stock_report.html", {"organization": member.organization, "rows": rows})

@login_required
@require_safe
def inventory_indicator(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READ_PROFILES)
    rows = _low_stock_rows(member.organization)
    return render(request, "inventory/inventory_indicator.html", {"organization": member.organization, "count": len(rows)})
