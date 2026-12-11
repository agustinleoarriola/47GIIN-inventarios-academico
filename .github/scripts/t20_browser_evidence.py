"""Recorridos T20 en la instalación efímera del workflow."""
import json
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.contrib.auth import get_user_model
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import CommercialPresentation, RawMaterial, Supplier

OUTPUT = Path("evidencias-t20")
BASE = "http://127.0.0.1:8000"
SAVE = "Guardar configuración"


def login(browser, username, password, destination):
    page = browser.new_page()
    page.goto(BASE + reverse("login") + "?next=" + destination)
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="Acceder").click()
    return page


def main():
    OUTPUT.mkdir(exist_ok=True)
    org = Organization.objects.create(code="olivar", display_name="Barra del Olivar")
    material = RawMaterial.objects.create(organization=org, code="naranja", name="Zumo de naranja", base_unit_id="ml")
    pack = CommercialPresentation.objects.create(material=material, code="botella", name="Botella de naranja",
                                                 package_quantity=750, package_unit_id="ml")
    supplier = Supplier.objects.create(organization=org, code="huerta", name="Huerta de la Vega")
    roles = OrganizationMembership.Profile
    password = secrets.token_urlsafe(24)
    for role in roles:
        user = get_user_model().objects.create_user(username="olivar_"+role.value, password=password)
        OrganizationMembership.objects.create(organization=org, user=user, profile=role)
    detail = reverse("catalog:replenishment_detail", args=[org.pk, material.pk])
    organization = reverse("access:organization_detail", args=[org.pk])
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = login(browser, "olivar_"+roles.RESPONSABLE, password, organization)
        page.get_by_role("link", name="Consultar reposición").click()
        page.get_by_role("link", name=material.name).click()
        page.get_by_label("Stock mínimo").fill("0")
        page.get_by_label("Stock objetivo").fill("0")
        page.get_by_label("Presentación de reposición").select_option(str(pack.pk))
        page.get_by_role("button", name=SAVE).click()
        expect(page.get_by_text("Introduce los tres valores", exact=False)).to_be_visible()
        page.screenshot(path=OUTPUT/"01-objetivo-invalido.png")
        page.get_by_label("Stock objetivo").fill("1250.000001")
        page.get_by_role("button", name=SAVE).click()
        expect(page.get_by_text("Estado de reposición: Configurada")).to_be_visible()
        page.get_by_role("link", name="Cambiar proveedor", exact=False).click()
        page.get_by_role("combobox", name="Proveedor").select_option(str(supplier.pk))
        page.get_by_role("button", name="Guardar proveedor").click()
        expect(page.get_by_text(supplier.name, exact=False)).to_be_visible()
        page.screenshot(path=OUTPUT/"02-configuracion.png")
        page.close()
        page = login(browser, "olivar_"+roles.ADMINISTRACION, password, detail)
        expect(page.get_by_text("Estado de reposición: Configurada")).to_be_visible()
        expect(page.get_by_role("button", name=SAVE)).to_have_count(0)
        page.screenshot(path=OUTPUT/"03-consulta.png")
        page.close()
        page = login(browser, "olivar_"+roles.BARTENDER, password, detail)
        assert page.goto(BASE+detail).status == 403
        page.screenshot(path=OUTPUT/"04-acceso-denegado.png")
        browser.close()
    report = {"commit": os.environ["GITHUB_SHA"], "resultado": "satisfactorio",
              "capturas": sorted(p.name for p in OUTPUT.glob("*.png"))}
    (OUTPUT/"resultados.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(report)


if __name__ == "__main__":
    main()
