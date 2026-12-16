"""Recorrido sintético integrado I3 y capturas comparables anteriores/posteriores a T27."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

REQUESTS_ALERTS_LINK = "Solicitudes y alertas"
APPROVE_REQUEST_BUTTON = "Aprobar solicitud"

from apps.access.models import Organization
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.inventory.models import InventoryMovement
from apps.inventory.services import stock_balance
from apps.replenishment.models import ReplenishmentAlert, ReplenishmentRequest, RequestEvent, Status

BASE = os.environ.get("T28_BASE_URL", "http://127.0.0.1:8000")
BEFORE = os.environ.get("T28_BEFORE_URL", "http://127.0.0.1:8001")
OUTPUT = Path(os.environ.get("T28_EVIDENCE_DIR", "evidencias-t28"))
MATERIAL_CODE = "muestra-concentrado"
RECIPE_CODE = "demo-cocktail-i2"


def run_seed(command):
    return subprocess.run(
        [sys.executable, "manage.py", command],
        capture_output=True,
        text=True,
        check=True,
    )


def bootstrap():
    seeded = run_seed("seed_i1_demo")
    credentials = {
        line.split(": ", 1)[0]: line.split(": ", 1)[1]
        for line in seeded.stdout.splitlines()
        if line.startswith("i1_") and ": " in line
    }
    run_seed("seed_i1_catalog")
    run_seed("seed_i2_demo")
    run_seed("seed_i2_initial_stock")
    required = {"i1_bartender", "i1_responsable", "i1_administracion"}
    if set(credentials) != required:
        raise AssertionError("El fixture sintético no generó las tres credenciales temporales esperadas.")
    for password in credentials.values():
        print("::add-mask::" + password)
    organization = Organization.objects.get(code=settings.I1_DEMO_ORGANIZATION_CODE, is_active=True)
    material = RawMaterial.objects.get(organization=organization, code=MATERIAL_CODE, is_active=True)
    presentation = CommercialPresentation.objects.get(material=material, code="presentacion-070")
    if stock_balance(organization=organization, material=material) != 2000:
        raise AssertionError("El saldo sintético inicial del concentrado no es 2000 ml.")
    return credentials, organization, material, presentation


def login(page, base, username, password):
    page.goto(base + reverse("login"), wait_until="networkidle")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="Acceder").click()
    page.wait_for_load_state("networkidle")
    expect(page.locator("#id_username")).to_have_count(0)


def click_link(page, name):
    link = page.get_by_role("link", name=name, exact=True)
    expect(link).to_be_visible(timeout=5000)
    link.click()
    page.wait_for_load_state("networkidle")


def enter_organization_home(page):
    expect(page.get_by_text("Pantalla de prueba protegida")).to_be_visible(timeout=5000)
    click_link(page, "Inicio")


def submit_preparation(page, recipe_name, another=False):
    if another:
        click_link(page, "Registrar otra preparación")
    page.get_by_label("Receta").select_option(label=recipe_name)
    page.get_by_label("Cócteles preparados").fill("1")
    page.get_by_role("button", name="Registrar preparación").click()
    page.wait_for_load_state("networkidle")
    expect(page.get_by_role("heading", name="Preparación registrada")).to_be_visible()
    expect(page.locator("tbody")).to_contain_text("70")
    expect(page.locator("tbody")).to_contain_text("ml")


def shot(page, path):
    page.screenshot(path=str(path), full_page=True)
    print("Captura auténtica:", path)


def integrated_flow(browser, credentials, organization, material, presentation):
    desktop = {"width": 1365, "height": 900}
    mobile = {"width": 390, "height": 844}
    reports = {}

    manager = browser.new_page(viewport=desktop, device_scale_factor=1)
    login(manager, BASE, "i1_responsable", credentials["i1_responsable"])
    enter_organization_home(manager)
    click_link(manager, "Configuración de reposición")
    click_link(manager, material.name)
    manager.locator("#id_minimum_stock").fill("1980.000000")
    manager.locator("#id_target_stock").fill("2000.000000")
    manager.locator("#id_replenishment_presentation").select_option(str(presentation.pk))
    manager.get_by_role("button", name="Guardar configuración").click()
    manager.wait_for_load_state("networkidle")
    expect(manager.get_by_text("Estado de reposición: Configurada")).to_be_visible()
    expect(manager.locator("#id_minimum_stock")).to_have_value("1980.000000")
    expect(manager.get_by_text("1980,000000 ml", exact=False)).to_be_visible()

    bartender = browser.new_page(viewport=desktop, device_scale_factor=1)
    login(bartender, BASE, "i1_bartender", credentials["i1_bartender"])
    expect(bartender.get_by_role("heading", name="Registrar preparación")).to_be_visible()
    submit_preparation(bartender, "Cóctel de la casa")
    click_link(manager, REQUESTS_ALERTS_LINK)
    pending_heading = manager.locator("main section h2").first.inner_text()
    pending_id = int(pending_heading.split("·", 1)[0].replace("Solicitud", "").strip())
    expect(manager.get_by_role("heading", name=f"Solicitud {pending_id} · {material.name}")).to_be_visible()
    expect(manager.get_by_role("button", name=APPROVE_REQUEST_BUTTON)).to_be_visible()
    manager.get_by_role("button", name=APPROVE_REQUEST_BUTTON).click()
    manager.wait_for_load_state("networkidle")
    expect(manager.locator("main section").first).to_contain_text("Aprobada")

    for _ in range(10):
        submit_preparation(bartender, "Cóctel de la casa", another=True)
    reports["preparaciones"] = 11
    reports["movimientos_filtrados_esperados"] = 12

    click_link(manager, REQUESTS_ALERTS_LINK)
    overview_text = manager.locator("main").inner_text()
    alert_match = re.search(r"Alerta (\d+)", overview_text)
    if not alert_match:
        raise AssertionError("No se presentó la alerta posterior a la solicitud aprobada.")
    alert_id = int(alert_match.group(1))
    expect(manager.get_by_text(f"Alerta {alert_id}")).to_be_visible()
    expect(manager.get_by_text("Necesidad adicional 700,000000 ml", exact=False)).to_be_visible()
    history = manager.get_by_text(f"Historial de la solicitud {pending_id}", exact=False)
    history.click()
    expect(manager.locator("details").first).to_contain_text("Aprobada")
    shot(manager, OUTPUT / "despues-t27" / "01-solicitud-historial-alerta-escritorio.png")
    manager.get_by_role("button", name="Revisar sin iniciar solicitud").click()
    manager.wait_for_load_state("networkidle")
    expect(manager.get_by_text("Revisada por", exact=False)).to_be_visible()

    click_link(manager, "Movimientos")
    manager.locator('select[name="material"]').select_option(str(material.pk))
    manager.get_by_role("button", name="Filtrar").click()
    manager.wait_for_load_state("networkidle")
    rows = manager.locator("tbody tr")
    expect(rows).to_have_count(12)
    movement_text = rows.all_text_contents()
    joined = " ".join(movement_text)
    if "−70" not in joined and "-70" not in joined:
        raise AssertionError("El informe filtrado no muestra cantidades negativas de consumo.")
    if ("2.000" not in joined and "2000" not in joined) or "ml" not in joined or "prep:" not in joined:
        raise AssertionError("El informe filtrado no muestra saldo inicial, unidad o referencias.")
    expect(manager.locator("thead")).to_contain_text("Fecha")
    expect(manager.locator("thead")).to_contain_text("Tipo")
    expect(manager.locator("thead")).to_contain_text("Referencia")
    reports["filas_informe_movimientos"] = len(movement_text)
    reports["informe_movimientos_orden"] = "descendente por fecha y clave"
    shot(manager, OUTPUT / "despues-t27" / "02-informe-movimientos-escritorio.png")
    manager.set_viewport_size(mobile)
    shot(manager, OUTPUT / "despues-t27" / "02-informe-movimientos-movil.png")

    manager.set_viewport_size(desktop)
    click_link(manager, "Stock bajo")
    low_rows = manager.locator("tbody tr")
    expect(low_rows).to_have_count(1)
    expect(low_rows.first).to_contain_text(material.name)
    expect(low_rows.first).to_contain_text("Aprobada")
    reports["filas_informe_stock_bajo"] = 1
    shot(manager, OUTPUT / "despues-t27" / "03-stock-bajo-escritorio.png")
    manager.set_viewport_size(mobile)
    shot(manager, OUTPUT / "despues-t27" / "03-stock-bajo-movil.png")

    manager.set_viewport_size(desktop)
    click_link(manager, "Indicador")
    expect(manager.locator("output")).to_have_text("1")
    reports["indicador"] = 1
    shot(manager, OUTPUT / "despues-t27" / "04-indicador-escritorio.png")
    manager.set_viewport_size(mobile)
    shot(manager, OUTPUT / "despues-t27" / "04-indicador-movil.png")

    admin = browser.new_page(viewport=desktop, device_scale_factor=1)
    login(admin, BASE, "i1_administracion", credentials["i1_administracion"])
    enter_organization_home(admin)
    for link_name in (REQUESTS_ALERTS_LINK, "Movimientos", "Stock bajo", "Indicador"):
        click_link(admin, link_name)
        expect(admin.locator("main")).to_be_visible()
        expect(admin.get_by_role("button", name=APPROVE_REQUEST_BUTTON)).to_have_count(0)
        expect(admin.get_by_role("button", name="Revisar sin iniciar solicitud")).to_have_count(0)
    click_link(admin, "Configuración de reposición")
    click_link(admin, material.name)
    expect(admin.get_by_role("button", name="Guardar configuración")).to_have_count(0)
    reports["administracion_consulta_sin_acciones_de_escritura"] = True

    forbidden = (
        reverse("preparations:create"),
        reverse("replenishment:overview", args=[organization.pk]),
        reverse("inventory:low_stock_report", args=[organization.pk]),
        reverse("inventory:inventory_indicator", args=[organization.pk]),
    )
    bartender.goto(BASE + reverse("preparations:create"), wait_until="networkidle")
    for path in forbidden[1:]:
        response = bartender.goto(BASE + path, wait_until="networkidle")
        if response.status != 403:
            raise AssertionError(f"Bartender recibió {response.status} en una ruta protegida: {path}")
    reports["bartender_denegaciones_server_side"] = 3

    return reports, pending_id, alert_id


def capture_before_t27(browser, credentials, organization, material):
    baseline_dir = OUTPUT / "antes-t27"
    desktop = {"width": 1365, "height": 900}
    mobile = {"width": 390, "height": 844}
    page = browser.new_page(viewport=desktop, device_scale_factor=1)
    login(page, BEFORE, "i1_responsable", credentials["i1_responsable"])
    paths = {
        "02-informe-movimientos": f"/inventario/organizaciones/{organization.pk}/movimientos/?material={material.pk}",
        "03-stock-bajo": f"/inventario/organizaciones/{organization.pk}/stock-bajo/",
        "04-indicador": f"/inventario/organizaciones/{organization.pk}/indicador/",
    }
    for name, path in paths.items():
        page.goto(BEFORE + path, wait_until="networkidle")
        expect(page.locator("main")).to_be_visible()
        shot(page, baseline_dir / f"{name}-escritorio.png")
        page.set_viewport_size(mobile)
        shot(page, baseline_dir / f"{name}-movil.png")
        page.set_viewport_size(desktop)
    page.close()


def main():
    (OUTPUT / "antes-t27").mkdir(parents=True, exist_ok=True)
    (OUTPUT / "despues-t27").mkdir(parents=True, exist_ok=True)
    credentials, organization, material, presentation = bootstrap()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        results, request_id, alert_id = integrated_flow(browser, credentials, organization, material, presentation)
        capture_before_t27(browser, credentials, organization, material)
        browser.close()
    request = ReplenishmentRequest.objects.get(pk=request_id, organization=organization, material=material)
    alert = ReplenishmentAlert.objects.get(pk=alert_id, approved_request=request)
    movements = list(InventoryMovement.objects.filter(organization=organization, raw_material=material).order_by("occurred_at", "pk"))
    running_balance = 0
    first_consumption_balance = None
    for movement in movements:
        running_balance += movement.quantity
        if movement.movement_type == InventoryMovement.MovementType.CONSUMPTION and first_consumption_balance is None:
            first_consumption_balance = running_balance
    final_balance = stock_balance(organization=organization, material=material)
    event_count = RequestEvent.objects.filter(request=request).count()
    if first_consumption_balance != 1930 or final_balance != 1230 or len(movements) != 12:
        raise AssertionError("Los saldos o movimientos del flujo integrado no coinciden con 1930/1230 ml y 12 filas.")
    if request.status != Status.APPROVED or alert.additional_quantity != 700 or alert.review is None:
        raise AssertionError("No se conservaron el estado aprobado, la alerta de 700 ml y su revisión.")
    results.update({
        "commit": os.environ.get("GITHUB_SHA", "unknown"),
        "baseline_commit": "d28d15534498572021d02c0a6151418440cbe2af",
        "organizacion_sintetica": organization.display_name,
        "materia_prima_sintetica": material.name,
        "saldo_tras_primer_consumo_ml": str(first_consumption_balance),
        "saldo_final_ml": str(final_balance),
        "cantidad_solicitud_aprobada_ml": str(request.suggested_quantity),
        "necesidad_adicional_alerta_ml": str(alert.additional_quantity),
        "solicitud_id": request.pk,
        "estado_solicitud": request.status,
        "eventos_solicitud": event_count,
        "alerta_id": alert.pk,
        "alerta_revisada": alert.review is not None,
        "movimientos_del_material": len(movements),
        "resultado": "satisfactorio",
        "capturas": sorted(str(path.relative_to(OUTPUT)) for path in OUTPUT.rglob("*.png")),
    })
    (OUTPUT / "resultados.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
