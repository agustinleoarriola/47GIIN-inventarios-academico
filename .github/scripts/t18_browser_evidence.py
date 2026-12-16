"""Validación HTTP visual T18 y capturas reales con Chromium/Playwright."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.contrib.auth.models import Group, Permission  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.urls import reverse  # noqa: E402

from apps.access.models import Organization, OrganizationMembership  # noqa: E402
from apps.catalog.models import RawMaterial  # noqa: E402
from apps.inventory.models import InventoryMovement  # noqa: E402
from apps.inventory.services import stock_balance  # noqa: E402
from apps.recipes.models import Recipe, RecipeIngredient  # noqa: E402
from apps.units.models import Unit  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402


BASE_URL = "http://127.0.0.1:8000"
OUTPUT = Path(os.environ.get("T18_EVIDENCE_DIR", "evidencias-t18"))
OUTPUT.mkdir(parents=True, exist_ok=True)
RESULTS: list[dict[str, object]] = []
ORGANIZATION_UPDATE_ROUTE = "access:organization_update"
ORGANIZATION_DETAIL_ROUTE = "access:organization_detail"
PROTECTED_TEST_ROUTE = "access:protected_test"
T18_REVIEW_NAME = "Barra Central · revisión T18"


def record(name: str, **details: object) -> None:
    RESULTS.append({"case": name, "result": "passed", **details})


def screenshot(page, name: str) -> None:
    page.screenshot(path=str(OUTPUT / name), full_page=True)


def assert_accessibility_basics(page) -> None:
    assert page.evaluate("Array.from(document.styleSheets).some(sheet => sheet.href?.endsWith('/static/access/site.css'))")
    assert page.locator('meta[name="viewport"]').count() == 1
    assert page.locator("main#main-content").count() == 1
    assert page.get_by_role("heading", level=1).count() == 1
    unlabeled = page.locator("main input:not([type='hidden']), main select, main textarea").evaluate_all(
        "(elements) => elements.filter((element) => !element.labels?.length && !element.getAttribute('aria-label') && !element.getAttribute('aria-labelledby')).length"
    )
    assert unlabeled == 0, "Hay controles de formulario sin etiqueta accesible."


def make_user(username: str, password: str, *, is_superuser: bool = False):
    user_model = get_user_model()
    user = user_model.objects.create_user(username=username, password=password, is_active=True)
    if is_superuser:
        user.is_staff = True
        user.is_superuser = True
        user.save(update_fields=["is_staff", "is_superuser"])
    return user


def prepare_database() -> dict[str, object]:
    """Use project seeds, then add isolated records for T18-only scenarios."""
    from io import StringIO

    seed_output = StringIO()
    call_command("seed_i1_demo", stdout=seed_output)
    generated = dict(
        (username, password)
        for username, password in re.findall(r"^(i1_[a-z_]+): (\S+)$", seed_output.getvalue(), re.M)
    )
    required = {"i1_bartender", "i1_responsable", "i1_administracion"}
    if set(generated) != required:
        raise AssertionError(f"El seed no generó las tres cuentas requeridas: {sorted(generated)}")
    call_command("seed_i1_catalog", stdout=StringIO())
    call_command("seed_i2_initial_stock", stdout=StringIO())
    call_command("seed_i2_demo", stdout=StringIO())

    primary = Organization.objects.get(code="i1-demo", is_active=True)
    other = Organization.objects.create(code="t18-ui-other", display_name="Barra Norte")
    archive = Organization.objects.create(code="t18-ui-archive", display_name="Barra Archivo")

    random_password = os.urandom(24).hex()
    other_admin = make_user("t18_other_admin", random_password)
    OrganizationMembership.objects.create(
        organization=other, user=other_admin,
        profile=OrganizationMembership.Profile.ADMINISTRACION,
    )

    archive_admin = make_user("t18_archive_admin", random_password)
    archive_membership = OrganizationMembership.objects.create(
        organization=archive, user=archive_admin,
        profile=OrganizationMembership.Profile.ADMINISTRACION,
    )
    ml = Unit.objects.get(code="ml", is_base=True)
    material = RawMaterial.objects.create(
        organization=archive, code="t18-archive-material",
        name="Concentrado de reserva", base_unit=ml,
    )
    recipe = Recipe.objects.create(
        organization=archive, code="t18-archive-recipe", name="Cóctel de archivo",
    )
    ingredient = RecipeIngredient.objects.create(
        recipe=recipe, raw_material=material,
        quantity=Decimal("20.000000"), unit=ml,
    )
    movement = InventoryMovement.objects.create(
        organization=archive, raw_material=material,
        quantity=Decimal("500.000000"), unit=ml,
        movement_type=InventoryMovement.MovementType.INITIAL,
        actor=None, actor_label="Carga inicial de prueba",
        source_reference="t14-initial:t18-browser-archive:v1",
    )
    balance_before = stock_balance(organization=archive, material=material)

    # This account receives exactly one direct global capability and no membership.
    creator_password = os.urandom(24).hex()
    creator = make_user("t18_platform_creator", creator_password)
    create_permission = Permission.objects.get(
        content_type__app_label="access", codename="create_organization"
    )
    creator.user_permissions.add(create_permission)

    # Prove a group-derived grant does not satisfy the interface policy.
    group = Group.objects.create(name="t18-browser-create-only-by-group")
    group.permissions.add(create_permission)
    grouped_admin = make_user("t18_group_admin", random_password)
    grouped_admin.groups.add(group)
    OrganizationMembership.objects.create(
        organization=primary, user=grouped_admin,
        profile=OrganizationMembership.Profile.ADMINISTRACION,
    )
    # Prove a superuser flag plus an authorized profile still is not the direct grant.
    superuser = make_user("t18_superuser_without_direct_grant", random_password, is_superuser=True)
    OrganizationMembership.objects.create(
        organization=primary, user=superuser,
        profile=OrganizationMembership.Profile.ADMINISTRACION,
    )

    return {
        "credentials": generated | {
            "t18_other_admin": random_password,
            "t18_archive_admin": random_password,
            "t18_platform_creator": creator_password,
            "t18_group_admin": random_password,
            "t18_superuser_without_direct_grant": random_password,
        },
        "primary": primary,
        "other": other,
        "archive": archive,
        "creator": creator,
        "grouped_admin": grouped_admin,
        "superuser": superuser,
        "archive_membership": archive_membership,
        "material": material,
        "recipe": recipe,
        "ingredient": ingredient,
        "movement": movement,
        "balance_before": balance_before,
    }


def wait_for_server(process: subprocess.Popen) -> None:
    for _ in range(40):
        if process.poll() is not None:
            raise RuntimeError(f"Django finalizó al iniciar (código {process.returncode}).")
        try:
            with urlopen(BASE_URL + reverse("login"), timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.5)
    raise TimeoutError("Django no estuvo disponible en el tiempo esperado.")


def login(page, username: str, credentials: dict[str, str]) -> None:
    page.goto(BASE_URL + reverse("login"))
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(credentials[username])
    page.get_by_role("button", name="Acceder").click()
    page.wait_for_load_state("networkidle")


def main() -> None:
    state = prepare_database()
    credentials = state["credentials"]
    primary: Organization = state["primary"]
    archive: Organization = state["archive"]
    material: RawMaterial = state["material"]
    recipe: Recipe = state["recipe"]
    ingredient: RecipeIngredient = state["ingredient"]
    movement: InventoryMovement = state["movement"]

    server_log = open(OUTPUT / "django-server.log", "w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "manage.py", "runserver", "127.0.0.1:8000", "--noreload", "--insecure"],
        stdout=server_log, stderr=subprocess.STDOUT,
    )
    try:
        wait_for_server(process)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)

            # 1. Responsable: read-only list and detail.
            page = context.new_page()
            login(page, "i1_responsable", credentials)
            page.goto(BASE_URL + reverse("access:organization_list"))
            assert page.locator("h1").inner_text() == "Organizaciones"
            assert page.get_by_text(primary.display_name).is_visible()
            assert page.get_by_role("link", name="Dar de alta organización").count() == 0
            screenshot(page, "01_responsable_lista.png")
            page.get_by_role("link", name=primary.display_name).click()
            assert page.locator("h1").inner_text() == primary.display_name
            assert page.get_by_role("link", name="Editar datos generales").count() == 0
            assert page.get_by_role("button", name="Desactivar organización").count() == 0
            screenshot(page, "02_responsable_consulta_solo_lectura.png")
            denied_edit = page.goto(BASE_URL + reverse(ORGANIZATION_UPDATE_ROUTE, args=[primary.pk]))
            assert denied_edit is not None and denied_edit.status == 403
            csrf = next(cookie["value"] for cookie in context.cookies() if cookie["name"] == "csrftoken")
            denied_post = page.request.post(
                BASE_URL + reverse(ORGANIZATION_UPDATE_ROUTE, args=[primary.pk]),
                form={"display_name": "Escritura de Responsable no permitida"},
                headers={"X-CSRFToken": csrf, "Referer": BASE_URL + reverse(PROTECTED_TEST_ROUTE)},
            )
            assert denied_post.status == 403
            record("Responsable: consulta propia; edición GET/POST denegada", status="200", denied_get=denied_edit.status, denied_post=denied_post.status, organization=primary.code)
            page.close()

            # 2. Administración: edit own organization.
            page = context.new_page()
            login(page, "i1_administracion", credentials)
            page.goto(BASE_URL + reverse(ORGANIZATION_DETAIL_ROUTE, args=[primary.pk]))
            page.get_by_role("link", name="Editar datos generales").click()
            page.locator("#id_display_name").fill(T18_REVIEW_NAME)
            page.get_by_role("button", name="Guardar").click()
            page.wait_for_load_state("networkidle")
            assert page.locator("h1").inner_text() == T18_REVIEW_NAME
            screenshot(page, "03_administracion_edicion_propia.png")
            record("Administración: edición de su organización", status="200", display_name=T18_REVIEW_NAME)
            page.close()

            # 3. Bartender: explicit server-side denial.
            page = context.new_page()
            login(page, "i1_bartender", credentials)
            response = page.goto(BASE_URL + reverse("access:organization_list"))
            assert response is not None and response.status == 403
            assert "Forbidden" in page.locator("body").inner_text()
            screenshot(page, "04_bartender_denegado.png")
            record("Bartender: gestión de organización denegada en servidor", status=response.status)
            page.close()

            # 4. Explicit individual global permission, with no membership created.
            page = context.new_page()
            page.goto(BASE_URL + reverse("login"))
            page.locator("#id_username").fill("t18_platform_creator")
            page.locator("#id_password").fill(credentials["t18_platform_creator"])
            page.get_by_role("button", name="Acceder").click()
            page.wait_for_load_state("networkidle")
            assert page.url.endswith(reverse("access:organization_create"))
            page.locator("#id_code").fill("t18-browser-created")
            page.locator("#id_display_name").fill("Barra de demostración autónoma")
            page.get_by_role("button", name="Guardar").click()
            success_output = page.get_by_role("status")
            assert success_output.inner_text().endswith("se creó correctamente.")
            assert success_output.evaluate("(element) => element.tagName.toLowerCase()") == "output"
            assert_accessibility_basics(page)
            assert page.get_by_text("No se han creado membresías ni perfiles").is_visible()
            screenshot(page, "05_alta_con_permiso_individual_sin_membresia.png")
            record("Alta autorizada individual; formulario accesible sin membresía y sin alta automática", status="200", organization="t18-browser-created")
            page.close()

            # Group membership/profile and superuser alone are not global grants.
            for username in ("t18_group_admin", "t18_superuser_without_direct_grant"):
                page = context.new_page()
                login(page, username, credentials)
                page.goto(BASE_URL + reverse(PROTECTED_TEST_ROUTE))
                assert page.get_by_role("link", name="Dar de alta organización").count() == 0
                if username == "t18_group_admin":
                    screenshot(page, "09_permiso_de_grupo_no_habilita_alta.png")
                denied = page.goto(BASE_URL + reverse("access:organization_create"))
                assert denied is not None and denied.status == 403
                record(f"{username}: grupo/superusuario y Administración no conceden alta", status=denied.status)
                page.close()

            # 5. Cross-tenant direct GET and POST.
            page = context.new_page()
            login(page, "t18_other_admin", credentials)
            foreign_detail = page.goto(BASE_URL + reverse(ORGANIZATION_DETAIL_ROUTE, args=[primary.pk]))
            assert foreign_detail is not None and foreign_detail.status == 404
            screenshot(page, "06_admin_de_otra_organizacion_denegado.png")
            foreign_edit = page.goto(BASE_URL + reverse(ORGANIZATION_UPDATE_ROUTE, args=[primary.pk]))
            assert foreign_edit is not None and foreign_edit.status == 404
            csrf = next(cookie["value"] for cookie in context.cookies() if cookie["name"] == "csrftoken")
            post = page.request.post(
                BASE_URL + reverse(ORGANIZATION_UPDATE_ROUTE, args=[primary.pk]),
                form={"display_name": "No autorizado"},
                headers={"X-CSRFToken": csrf, "Referer": BASE_URL + reverse(PROTECTED_TEST_ROUTE)},
            )
            assert post.status == 404
            record("Administración de otra organización: GET detalle/edición y POST ajenos denegados", get_detail=foreign_detail.status, get_edit=foreign_edit.status, post=post.status)
            page.close()

            # 6. Logical deactivation preserves memberships, catalog, recipes, movements and balance.
            page = context.new_page()
            login(page, "t18_archive_admin", credentials)
            page.goto(BASE_URL + reverse(ORGANIZATION_DETAIL_ROUTE, args=[archive.pk]))
            page.get_by_role("button", name="Desactivar organización").click()
            assert page.locator("h1").inner_text() == "Organización desactivada"
            screenshot(page, "07_baja_logica_y_relaciones_conservadas.png")
            page.close()

            # I1/I2 interface smoke check. ORM assertions run after Playwright exits
            # because its sync wrapper owns an asyncio loop.
            screenshot_page = context.new_page()
            login(screenshot_page, "i1_responsable", credentials)
            screenshot_page.goto(BASE_URL + reverse("catalog:material_list"))
            assert screenshot_page.locator("tbody tr").count() >= 2
            screenshot(screenshot_page, "08_regresion_catalogo_i1_i2.png")
            screenshot_page.close()
            browser.close()

    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        server_log.close()

    # Database assertions intentionally run outside sync_playwright's event loop.
    primary.refresh_from_db()
    assert primary.display_name == T18_REVIEW_NAME
    created = Organization.objects.get(code="t18-browser-created")
    assert created.display_name == "Barra de demostración autónoma"
    assert not OrganizationMembership.objects.filter(organization=created).exists()
    record("Persistencia del alta autorizada sin membresía automática", organization=created.code, memberships=0)

    archive.refresh_from_db()
    assert archive.is_active is False
    assert OrganizationMembership.objects.filter(pk=state["archive_membership"].pk).exists()
    assert RawMaterial.objects.filter(pk=material.pk).exists()
    assert Recipe.objects.filter(pk=recipe.pk).exists()
    assert RecipeIngredient.objects.filter(pk=ingredient.pk).exists()
    assert InventoryMovement.objects.filter(pk=movement.pk).exists()
    balance_after = stock_balance(organization=archive, material=material)
    assert balance_after == state["balance_before"] == Decimal("500.000000")
    record("Desactivación lógica conserva membresía, catálogo, receta, movimiento y saldo", active=archive.is_active, balance_before=str(state["balance_before"]), balance_after=str(balance_after), movement_id=movement.pk)

    concentrado = RawMaterial.objects.get(organization=primary, code="muestra-concentrado")
    esencia = RawMaterial.objects.get(organization=primary, code="muestra-esencia")
    balances = {
        concentrado.code: str(stock_balance(organization=primary, material=concentrado)),
        esencia.code: str(stock_balance(organization=primary, material=esencia)),
    }
    assert balances == {"muestra-concentrado": "2000.000000", "muestra-esencia": "500.000000"}
    record("Regresión de I1/I2: catálogo y saldos iniciales intactos", balances_ml=balances)

    report = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit": os.environ.get("GITHUB_COMMIT", "unknown"),
        "database_engine": "PostgreSQL 17.12 (GitHub Actions service container)",
        "browser": "Chromium headless via Playwright",
        "suite": "Se ejecuta en el job antes de este flujo; no se atribuye aquí un nuevo número de pruebas.",
        "cases": RESULTS,
        "screenshots": sorted(path.name for path in OUTPUT.glob("*.png")),
    }
    (OUTPUT / "RESULTADOS_T18_E2E.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"result": "passed", "cases": len(RESULTS), "screenshots": report["screenshots"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
