"""Evidencia de proveedores en la base temporal de CI, con cuentas sintéticas."""
import json
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.contrib.auth import get_user_model
from django.urls import reverse
from playwright.sync_api import expect, sync_playwright

from apps.access.models import Organization, OrganizationMembership
from apps.catalog.models import Supplier


EDITED_NAME = "Huerta del Río"


def main():
    output = Path("evidencias-t19")
    output.mkdir(exist_ok=True)
    organization = Organization.objects.create(code="prado", display_name="Barra del Prado")
    other = Organization.objects.create(code="mirador", display_name="Barra del Mirador")
    foreign = Supplier.objects.create(organization=other, name="Huerta de Mayo", code="huerta")
    password = secrets.token_urlsafe(24)
    roles = OrganizationMembership.Profile
    for role in roles:
        user = get_user_model().objects.create_user(username=f"prado_{role.value}", password=password)
        OrganizationMembership.objects.create(organization=organization, user=user, profile=role)

    base = "http://127.0.0.1:8000"
    org_detail = reverse("access:organization_detail", args=[organization.pk])
    listing = reverse("catalog:supplier_list", args=[organization.pk])
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for role in (roles.RESPONSABLE, roles.ADMINISTRACION, roles.BARTENDER):
            page = browser.new_page()
            page.goto(base + reverse("login") + "?next=" + org_detail)
            page.locator("#id_username").fill(f"prado_{role.value}")
            page.locator("#id_password").fill(password)
            page.get_by_role("button", name="Acceder").click()
            if role == roles.BARTENDER:
                assert page.goto(base + listing).status == 403
                page.screenshot(path=output / "04-acceso-denegado.png")
            else:
                page.get_by_role("link", name="Consultar proveedores").click()
                expect(page.get_by_text(foreign.name)).to_have_count(0)
                create = page.get_by_role("link", name="Dar de alta proveedor")
                if role == roles.RESPONSABLE:
                    create.click()
                    page.get_by_label("Código").fill("abril")
                    page.get_by_label("Nombre").fill("Huerta de Abril")
                    page.get_by_role("button", name="Guardar").click()
                    expect(page.get_by_role("heading", name="Huerta de Abril")).to_be_visible()
                    page.screenshot(path=output / "01-alta.png")
                    page.get_by_role("link", name="Editar proveedor").click()
                    page.get_by_label("Nombre").fill(EDITED_NAME)
                    page.get_by_role("button", name="Guardar").click()
                    expect(page.get_by_role("heading", name=EDITED_NAME)).to_be_visible()
                    page.get_by_role("button", name="Desactivar proveedor").click()
                    expect(page.get_by_text("Inactivo", exact=True)).to_be_visible()
                    page.screenshot(path=output / "02-baja-logica.png")
                else:
                    expect(create).to_have_count(0)
                    page.get_by_role("link", name=EDITED_NAME).click()
                    expect(page.get_by_text("Inactivo", exact=True)).to_be_visible()
                    expect(page.get_by_role("button", name="Desactivar proveedor")).to_have_count(0)
                    page.screenshot(path=output / "03-consulta-administracion.png")
            page.close()
        browser.close()
    assert Supplier.objects.filter(organization=organization, code="abril", is_active=False).exists()
    report = {"commit": os.environ["GITHUB_SHA"], "perfiles": [role.value for role in roles],
              "resultado": "satisfactorio", "capturas": sorted(p.name for p in output.glob("*.png"))}
    (output / "resultados.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(report)


if __name__ == "__main__":
    main()
