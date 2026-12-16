from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Event
from unittest.mock import patch
from uuid import uuid4
from django.db import close_old_connections, connection, transaction
from django.test import Client, TransactionTestCase
from django.urls import reverse
from apps.access.models import OrganizationMembership
from apps.catalog.models import CommercialPresentation, RawMaterial
from apps.units.models import Unit
from apps.inventory.models import InventoryMovement
from apps.inventory.services import record_movement, stock_balance
from apps.preparations.services import register_preparation
from apps.recipes.models import Recipe, RecipeIngredient
from apps.replenishment.models import ReplenishmentAlert, ReplenishmentRequest, RequestEvent, Status
from apps.replenishment.services import create_request, review_request

class LowStockFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        for code, name, dimension, factor, is_base in (("ml", "Mililitro", "volume", Decimal("1"), True), ("L", "Litro", "volume", Decimal("1000"), False), ("g", "Gramo", "mass", Decimal("1"), True)):
            Unit.objects.get_or_create(code=code, defaults={"name": name, "dimension": dimension, "factor_to_base": factor, "is_base": is_base})
        from apps.preparations.tests import PreparationTests
        PreparationTests.setUpTestData.__func__(cls)
        cls.pack=cls.water.presentations.create(code="low-pack",name="Envase stock",package_quantity=Decimal("1"),package_unit=cls.ml,is_active=True)
        cls.boundary=RawMaterial.objects.create(organization=cls.org,code="low-boundary",name="Materia frontera",base_unit=cls.ml)
        cls.boundary_pack=CommercialPresentation.objects.create(material=cls.boundary,code="boundary-pack",name="Envase frontera",package_quantity=Decimal("1"),package_unit=cls.ml,is_active=True)
        from django.contrib.auth import get_user_model
        cls.admin=get_user_model().objects.create_user(username="low-admin",password="demo-pass-12345")
        OrganizationMembership.objects.create(organization=cls.org,user=cls.admin,profile=OrganizationMembership.Profile.ADMINISTRACION)
    def _fixture_teardown(self):
        from django.db import connection
        if not connection.settings_dict["NAME"].startswith("test_"):
            raise RuntimeError("La limpieza transaccional solo puede ejecutarse en una base test_*.")
        tables=(("replenishment_replenishmentrequest","request_no_truncate"),("replenishment_requestevent","event_no_truncate"),("inventory_inventorymovement","inventory_movement_immutable","inventory_movement_no_truncate"),("preparations_preparation","preparation_immutable","preparation_no_truncate"),("preparations_preparationconsumption","preparation_consumption_immutable","preparation_consumption_no_truncate"))
        try:
            with connection.cursor() as cursor:
                for table,*triggers in tables:
                    for trigger in triggers: cursor.execute(f"ALTER TABLE {table} DISABLE TRIGGER {trigger}")
            super()._fixture_teardown()
        finally:
            with connection.cursor() as cursor:
                for table,*triggers in tables:
                    for trigger in triggers: cursor.execute(f"ALTER TABLE {table} ENABLE TRIGGER {trigger}")
    def setUp(self): self.setUpTestData()
    def url(self): return reverse("inventory:low_stock_report",args=[self.org.pk])
    def configure(self,minimum="10.000000",target="20.000000",material=None,pack=None):
        material=material or self.water; material.minimum_stock=Decimal(minimum); material.target_stock=Decimal(target); material.replenishment_presentation=pack or (self.boundary_pack if material.pk == self.boundary.pk else self.pack); material.save(); return material
    def movement(self,quantity,ref,material=None):
        quantity=Decimal(quantity); return record_movement(organization=self.org,material=material or self.boundary,actor=self.responsable,quantity=quantity,movement_type=InventoryMovement.MovementType.IN if quantity > 0 else InventoryMovement.MovementType.OUT,source_reference=ref)
    def read_as(self,user=None):
        user=user or self.responsable; self.client.login(username=user.username,password="demo-pass-12345"); return self.client.get(self.url())

class LowStockReportTests(LowStockFixtureMixin,TransactionTestCase):
    reset_sequences=True
    def test_exact_threshold_boundaries(self):
        self.configure(material=self.boundary); self.assertContains(self.read_as(),self.boundary.name); self.movement("9.999999","t25:999999"); self.assertContains(self.read_as(),self.boundary.name)
    def test_equal_and_above_thresholds(self):
        self.configure(material=self.boundary); self.movement("10.000000","t25:equal"); self.assertNotContains(self.read_as(),self.boundary.name); self.movement("0.000001","t25:above"); self.assertNotContains(self.read_as(),self.boundary.name)
    def test_zero_and_suspended_are_excluded(self):
        self.configure(material=self.boundary); self.assertContains(self.read_as(),self.boundary.name); self.boundary_pack.is_active=False; self.boundary_pack.save(update_fields=["is_active"]); self.assertNotContains(self.read_as(),self.boundary.name); self.boundary_pack.is_active=True; self.boundary_pack.save(update_fields=["is_active"]); self.boundary.is_active=False; self.boundary.save(update_fields=["is_active"]); self.assertNotContains(self.read_as(),self.boundary.name)
    def test_no_request_and_request_priority(self):
        self.configure(material=self.boundary)
        self.assertEqual(stock_balance(organization=self.org, material=self.boundary), Decimal("0.000000"))
        response = self.read_as()
        row = next(row for row in response.context["rows"] if row["material"].pk == self.boundary.pk)
        self.assertIsNone(row["request"])
        self.assertContains(response, self.boundary.name)
        self.configure(minimum="4500", target="5000", material=self.water)
        self.assertEqual(stock_balance(organization=self.org, material=self.water), Decimal("5000.000000"))
        self.assertNotContains(self.read_as(), self.water.name)
        prep = register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        pending = ReplenishmentRequest.objects.get(material=self.water)
        response = self.read_as()
        row = next(row for row in response.context["rows"] if row["material"].pk == self.water.pk)
        self.assertEqual(row["request"].pk, pending.pk)
        review_request(organization_id=self.org.pk, request_id=pending.pk, actor=self.responsable, status=Status.APPROVED)
        source = prep.consumptions.get(material=self.water)
        rejected = create_request(organization_id=self.org.pk, material_id=self.water.pk, presentation_id=self.pack.pk, quantity=Decimal("1"), consumption_id=source.pk, actor=self.responsable)
        review_request(organization_id=self.org.pk, request_id=rejected.pk, actor=self.responsable, status=Status.REJECTED)
        response = self.read_as()
        row = next(row for row in response.context["rows"] if row["material"].pk == self.water.pk)
        self.assertEqual(row["request"].pk, pending.pk)
        self.assertContains(response, "Aprobada")
        self.assertNotContains(response, "Referencia histórica")

    def test_status_priority_and_latest_rejected_are_deterministic(self):
        self.movement("1000", "t25:priority:initial", self.boundary)
        recipe = Recipe.objects.create(organization=self.org, code="low-priority", name="Receta frontera")
        RecipeIngredient.objects.create(recipe=recipe, raw_material=self.boundary, quantity=Decimal("1"), unit=self.ml)
        preparations = [
            register_preparation(organization=self.org, actor=self.bartender, recipe_id=recipe.pk, produced_quantity=1, idempotency_key=uuid4())
            for _ in range(5)
        ]
        self.configure(minimum="2000", target="3000", material=self.boundary)
        sources = [prep.consumptions.get(material=self.boundary) for prep in preparations]

        rejected_old = create_request(organization_id=self.org.pk, material_id=self.boundary.pk, presentation_id=self.boundary_pack.pk, quantity=Decimal("1"), consumption_id=sources[0].pk, actor=self.responsable)
        review_request(organization_id=self.org.pk, request_id=rejected_old.pk, actor=self.responsable, status=Status.REJECTED)
        rejected_latest = create_request(organization_id=self.org.pk, material_id=self.boundary.pk, presentation_id=self.boundary_pack.pk, quantity=Decimal("1"), consumption_id=sources[1].pk, actor=self.responsable)
        review_request(organization_id=self.org.pk, request_id=rejected_latest.pk, actor=self.responsable, status=Status.REJECTED)
        response = self.read_as()
        rows = [row for row in response.context["rows"] if row["material"].pk == self.boundary.pk]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["request"].pk, rejected_latest.pk)
        self.assertContains(response, "Referencia histórica")

        pending = create_request(organization_id=self.org.pk, material_id=self.boundary.pk, presentation_id=self.boundary_pack.pk, quantity=Decimal("1"), consumption_id=sources[2].pk, actor=self.responsable)
        response = self.read_as()
        rows = [row for row in response.context["rows"] if row["material"].pk == self.boundary.pk]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["request"].pk, pending.pk)
        review_request(organization_id=self.org.pk, request_id=pending.pk, actor=self.responsable, status=Status.APPROVED)

        approved_latest = create_request(organization_id=self.org.pk, material_id=self.boundary.pk, presentation_id=self.boundary_pack.pk, quantity=Decimal("1"), consumption_id=sources[3].pk, actor=self.responsable)
        response = self.read_as()
        rows = [row for row in response.context["rows"] if row["material"].pk == self.boundary.pk]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["request"].pk, approved_latest.pk)
        review_request(organization_id=self.org.pk, request_id=approved_latest.pk, actor=self.responsable, status=Status.APPROVED)
        self.assertGreater(approved_latest.pk, pending.pk)

        rejected_after_approval = create_request(organization_id=self.org.pk, material_id=self.boundary.pk, presentation_id=self.boundary_pack.pk, quantity=Decimal("1"), consumption_id=sources[4].pk, actor=self.responsable)
        review_request(organization_id=self.org.pk, request_id=rejected_after_approval.pk, actor=self.responsable, status=Status.REJECTED)
        response = self.read_as()
        rows = [row for row in response.context["rows"] if row["material"].pk == self.boundary.pk]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["request"].pk, approved_latest.pk)

    def test_report_snapshot_stays_consistent_during_concurrent_write(self):
        self.movement("1000", "t25:report-snapshot:initial", self.boundary)
        recipe = Recipe.objects.create(organization=self.org, code="low-snapshot", name="Receta instantánea")
        RecipeIngredient.objects.create(recipe=recipe, raw_material=self.boundary, quantity=Decimal("1"), unit=self.ml)
        preparation = register_preparation(organization=self.org, actor=self.bartender, recipe_id=recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        consumption_id = preparation.consumptions.get(material=self.boundary).pk
        self.configure(minimum="1000", target="2000", material=self.boundary)
        self.assertEqual(stock_balance(organization=self.org, material=self.boundary), Decimal("999.000000"))
        self.assertFalse(ReplenishmentRequest.objects.filter(material=self.boundary).exists())
        snapshot_read = Event()
        writer_finished = Event()
        backend_pids = {}
        original_balance = stock_balance

        def pause_after_balance(**kwargs):
            value = original_balance(**kwargs)
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid()")
                backend_pids["report"] = cursor.fetchone()[0]
            snapshot_read.set()
            if not writer_finished.wait(timeout=20):
                raise AssertionError("La escritura concurrente no terminó durante el informe.")
            return value

        def read_report():
            close_old_connections()
            try:
                client = Client()
                client.force_login(self.responsable)
                response = client.get(self.url())
                rows = [row for row in response.context["rows"] if row["material"].pk == self.boundary.pk]
                self.assertEqual(len(rows), 1)
                row = rows[0]
                return response.status_code, row["balance"], row["material"].minimum_stock, row["request"].pk if row["request"] else None
            finally:
                close_old_connections()

        def write_concurrently():
            close_old_connections()
            try:
                if not snapshot_read.wait(timeout=20):
                    raise AssertionError("El informe no estableció su instantánea antes de la escritura.")
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    backend_pids["writer"] = cursor.fetchone()[0]
                with transaction.atomic():
                    material = RawMaterial.objects.get(pk=self.boundary.pk)
                    material.minimum_stock = Decimal("999.000000")
                    material.target_stock = Decimal("2000.000000")
                    material.replenishment_presentation = self.boundary_pack
                    material.save()
                    record_movement(organization=self.org, material=material, actor=self.responsable, quantity=Decimal("1.000000"), movement_type=InventoryMovement.MovementType.IN, source_reference="t25:report-snapshot:concurrent")
                    request = create_request(organization_id=self.org.pk, material_id=material.pk, presentation_id=self.boundary_pack.pk, quantity=Decimal("1.000000"), consumption_id=consumption_id, actor=self.responsable)
                return request.pk
            finally:
                writer_finished.set()
                close_old_connections()

        with patch("apps.inventory.views.stock_balance", side_effect=pause_after_balance):
            with ThreadPoolExecutor(max_workers=2) as pool:
                report_future = pool.submit(read_report)
                write_future = pool.submit(write_concurrently)
                report_result = report_future.result(timeout=30)
                request_id = write_future.result(timeout=30)
        self.assertEqual(len(set(backend_pids.values())), 2)
        self.assertEqual(report_result, (200, Decimal("999.000000"), Decimal("1000.000000"), None))
        self.boundary.refresh_from_db()
        self.assertEqual(self.boundary.minimum_stock, Decimal("999.000000"))
        self.assertEqual(stock_balance(organization=self.org, material=self.boundary), Decimal("1000.000000"))
        self.assertTrue(ReplenishmentRequest.objects.filter(pk=request_id, material=self.boundary).exists())

    def test_rejected_is_historical_and_single_row(self):
        self.configure(minimum="4500",target="5000"); register_preparation(organization=self.org,actor=self.bartender,recipe_id=self.recipe.pk,produced_quantity=1,idempotency_key=uuid4()); request=ReplenishmentRequest.objects.get(material=self.water); review_request(organization_id=self.org.pk,request_id=request.pk,actor=self.responsable,status=Status.REJECTED); response=self.read_as(); self.assertContains(response,"Rechazada"); self.assertContains(response,"Referencia histórica"); self.assertEqual(response.content.count(self.water.name.encode()),1)

    def test_administration_external_exclusion_and_read_only(self):
        self.configure(material=self.boundary)
        self.configure(minimum="4500", target="5000", material=self.water)
        register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        approved = ReplenishmentRequest.objects.get(material=self.water, status=Status.PENDING)
        review_request(organization_id=self.org.pk, request_id=approved.pk, actor=self.responsable, status=Status.APPROVED)
        register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk, produced_quantity=1, idempotency_key=uuid4())
        self.assertTrue(ReplenishmentAlert.objects.exists())

        foreign_pack = CommercialPresentation.objects.create(material=self.foreign_material, code="foreign-pack", name="Envase externo", package_quantity=Decimal("1"), package_unit=self.ml, is_active=True)
        self.foreign_material.minimum_stock = Decimal("10")
        self.foreign_material.target_stock = Decimal("20")
        self.foreign_material.replenishment_presentation = foreign_pack
        self.foreign_material.save()
        InventoryMovement.objects.create(organization=self.other_org, raw_material=self.foreign_material, quantity=Decimal("1"), unit=self.ml, movement_type="initial", source_reference="t14-initial:foreign-low", actor=None, actor_label="Sistema")

        def rows(model):
            fields = [field.attname for field in model._meta.concrete_fields]
            return tuple(model.objects.order_by("pk").values_list(*fields))

        def state():
            balances = tuple(stock_balance(organization=organization, material=material) for organization, material in ((self.org, self.boundary), (self.org, self.water), (self.other_org, self.foreign_material)))
            return (rows(InventoryMovement), rows(ReplenishmentRequest), rows(RequestEvent), rows(ReplenishmentAlert), balances)

        before = state()
        self.assertGreater(len(before[1]), 0)
        self.assertGreater(len(before[2]), 0)
        self.assertGreater(len(before[3]), 0)
        response = self.read_as()
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.foreign_material.name)
        self.assertEqual(self.read_as(self.admin).status_code, 200)
        self.client.login(username=self.bartender.username, password="demo-pass-12345")
        self.assertEqual(self.client.get(self.url()).status_code, 403)
        self.client.login(username=self.responsable.username, password="demo-pass-12345")
        self.assertEqual(self.client.get(reverse("inventory:low_stock_report", args=[self.other_org.pk])).status_code, 404)
        self.assertEqual(before, state())

class LowStockConsistencyTests(LowStockFixtureMixin,TransactionTestCase):
    reset_sequences=True
    def test_two_connections_keep_snapshot_consistent(self):
        from django.db import connection
        self.configure(material=self.boundary); params=connection.get_connection_params(); first=connection.Database.connect(**params); second=connection.Database.connect(**params); reference="t25:concurrent"
        try:
            first.execute("BEGIN ISOLATION LEVEL REPEATABLE READ"); before=first.execute("SELECT COUNT(*) FROM inventory_inventorymovement WHERE raw_material_id=%s",(self.boundary.pk,)).fetchone()[0]; second.execute("BEGIN"); second.execute("INSERT INTO inventory_inventorymovement (organization_id,raw_material_id,quantity,unit_id,movement_type,occurred_at,actor_id,actor_label,source_reference) VALUES (%s,%s,%s,%s,%s,NOW(),NULL,%s,%s)",(self.org.pk,self.boundary.pk,Decimal("1"),self.ml.pk,"initial","Sistema",reference)); second.commit(); after=first.execute("SELECT COUNT(*) FROM inventory_inventorymovement WHERE raw_material_id=%s",(self.boundary.pk,)).fetchone()[0]; self.assertEqual(after,before); first.rollback()
        finally: first.close(); second.close()


class InventoryIndicatorTests(LowStockFixtureMixin, TransactionTestCase):
    reset_sequences = True
    def indicator_url(self): return reverse("inventory:inventory_indicator", args=[self.org.pk])
    def test_zero_and_positive_count_match_report(self):
        self.client.login(username=self.responsable.username, password="demo-pass-12345")
        zero=self.client.get(self.indicator_url()); self.assertContains(zero,"<output>0</output>",html=True)
        self.configure(material=self.boundary); report=self.client.get(self.url()); indicator=self.client.get(self.indicator_url())
        self.assertContains(indicator,"<output>1</output>",html=True)
        self.assertEqual(indicator.context["count"],len(report.context["rows"]))
    def test_threshold_inactive_permissions_isolation_and_read_only(self):
        self.configure(material=self.boundary); self.movement("10.000000","t26:equal"); self.client.login(username=self.responsable.username,password="demo-pass-12345"); self.assertContains(self.client.get(self.indicator_url()),"<output>0</output>",html=True)
        self.movement("-0.000001","t26:below"); before=(InventoryMovement.objects.count(),ReplenishmentRequest.objects.count(),RequestEvent.objects.count(),ReplenishmentAlert.objects.count())
        self.assertContains(self.client.get(self.indicator_url()),"<output>1</output>",html=True)
        self.boundary.is_active=False; self.boundary.save(update_fields=["is_active"]); self.assertContains(self.client.get(self.indicator_url()),"<output>0</output>",html=True)
        self.client.login(username=self.admin.username,password="demo-pass-12345"); self.assertEqual(self.client.get(self.indicator_url()).status_code,200)
        self.client.login(username=self.bartender.username,password="demo-pass-12345"); self.assertEqual(self.client.get(self.indicator_url()).status_code,403)
        self.client.login(username=self.responsable.username,password="demo-pass-12345"); self.assertEqual(self.client.get(reverse("inventory:inventory_indicator",args=[self.other_org.pk])).status_code,404)
        self.assertEqual(before,(InventoryMovement.objects.count(),ReplenishmentRequest.objects.count(),RequestEvent.objects.count(),ReplenishmentAlert.objects.count()))
