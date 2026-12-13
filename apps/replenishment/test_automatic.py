from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.catalog.models import CommercialPresentation
from apps.inventory.models import InventoryMovement
from apps.preparations.models import Preparation, PreparationConsumption, PreparationRequest
from apps.preparations.services import register_preparation
from .automatic import _round_packages
from .models import ReplenishmentAlert, ReplenishmentRequest, RequestEvent, Status
from .services import review_request


class AutomaticTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from apps.preparations.tests import PreparationTests
        PreparationTests.setUpTestData.__func__(cls)
        cls.pack = CommercialPresentation.objects.create(material=cls.water, name="Botella de agua",
                                                         code="botella", package_quantity=Decimal("0.5"), package_unit=cls.liter)

    def prepare(self, key=None, batches=1):
        return register_preparation(organization=self.org, actor=self.bartender, recipe_id=self.recipe.pk,
                                    produced_quantity=batches, idempotency_key=key or uuid4())

    def configure(self, minimum, target, material=None, pack=None):
        material = material or self.water
        material.minimum_stock = Decimal(minimum)
        material.target_stock = Decimal(target)
        material.replenishment_presentation = pack or self.pack
        material.save()

    def test_above_minimum(self):
        self.configure("4299.999999", "4800")
        self.prepare()
        self.assertFalse(ReplenishmentRequest.objects.exists())

    def test_equal_minimum(self):
        self.configure("4300", "4800")
        self.prepare()
        self.assertFalse(ReplenishmentRequest.objects.exists())

    def test_just_below_minimum_exact_multiple_and_source(self):
        self.configure("4300.000001", "4800")
        prep = self.prepare()
        request = ReplenishmentRequest.objects.get()
        event = request.events.get()
        self.assertEqual(request.suggested_quantity, Decimal("500"))
        self.assertEqual((request.authorship, request.created_by_id, event.authorship, event.actor_id),
                         ("system", None, "system", None))
        self.assertEqual(event.consumption.preparation, prep)
        self.assertEqual(event.consumption.movement.actor, self.bartender)

    def test_pending_reuses_historical_pack_after_configuration_change(self):
        self.configure("4500", "5000.000001")
        self.prepare()
        request = ReplenishmentRequest.objects.get()
        self.assertEqual(request.suggested_quantity, Decimal("1000"))
        large = CommercialPresentation.objects.create(material=self.water, name="Garrafa de agua", code="garrafa",
                                                      package_quantity=Decimal("2"), package_unit=self.liter)
        self.configure("4500", "5000.000001", pack=large)
        self.prepare()
        request.refresh_from_db()
        self.assertEqual((request.suggested_quantity, request.presentation_id), (Decimal("1500"), self.pack.pk))
        self.assertEqual(request.events.last().previous_quantity, Decimal("1000"))
        self.assertEqual(request.events.last().authorship, "system")

    def test_replay_and_same_quantity_do_not_append_events(self):
        self.pack.package_quantity = Decimal("5")
        self.pack.save()
        self.configure("4500", "5000")
        key = uuid4()
        self.prepare(key)
        self.prepare(key)
        self.prepare()
        self.assertEqual(Preparation.objects.count(), 2)
        self.assertEqual(RequestEvent.objects.count(), 1)

    def test_suspended_and_unconfigured_materials(self):
        self.configure("4500", "5000")
        self.pack.is_active = False
        self.pack.save()
        self.prepare()
        self.assertFalse(ReplenishmentRequest.objects.exists())

    def test_multiple_materials(self):
        syrup_pack = CommercialPresentation.objects.create(material=self.syrup, name="Frasco de sirope", code="frasco",
                                                           package_quantity=Decimal("10"), package_unit=self.ml)
        self.configure("4500", "5000")
        self.configure("96", "105", material=self.syrup, pack=syrup_pack)
        self.prepare()
        self.assertEqual(dict(ReplenishmentRequest.objects.values_list("material_id", "suggested_quantity")),
                         {self.water.pk: Decimal("1000"), self.syrup.pk: Decimal("10")})

    def test_after_approval_alert_only_for_uncovered_quantity(self):
        self.pack.package_quantity = Decimal("2")
        self.pack.save()
        self.configure("4500", "5000")
        self.prepare()
        approved = ReplenishmentRequest.objects.get()
        review_request(request_id=approved.pk, organization_id=self.org.pk, actor=self.responsable, status=Status.APPROVED)
        self.prepare()
        self.assertFalse(ReplenishmentAlert.objects.exists())
        key = uuid4()
        prep = self.prepare(key)
        self.prepare(key)
        alert = ReplenishmentAlert.objects.get()
        self.assertEqual((alert.approved_request_id, alert.consumption.preparation_id), (approved.pk, prep.pk))
        self.assertEqual(alert.additional_quantity, Decimal("2000"))
        self.assertEqual(approved.events.count(), 2)
        self.assertEqual(ReplenishmentRequest.objects.count(), 1)

    def test_overflow_rolls_back_all_writes(self):
        self.configure("4500", "5000")
        syrup_pack = CommercialPresentation.objects.create(material=self.syrup, name="Depósito de sirope", code="deposito",
                                                           package_quantity=Decimal("600000000000000000"), package_unit=self.ml)
        self.configure("100", "999999999999999999.999999", material=self.syrup, pack=syrup_pack)
        movements = InventoryMovement.objects.count()
        with self.assertRaises(ValidationError):
            self.prepare()
        for model in (Preparation, PreparationRequest, PreparationConsumption, RequestEvent,
                      ReplenishmentRequest, ReplenishmentAlert):
            self.assertFalse(model.objects.exists())
        self.assertEqual(InventoryMovement.objects.count(), movements)

    def test_rejected_consumption_and_unrelated_movement(self):
        self.configure("5500", "6000")
        InventoryMovement.objects.create(organization=self.org, raw_material=self.water, unit=self.ml,
                                         quantity=Decimal("1"), movement_type="initial", actor=self.responsable,
                                         actor_label="Carga inicial", source_reference="t22:agua")
        with self.assertRaises(ValidationError):
            self.prepare(batches=20)
        self.assertFalse(RequestEvent.objects.exists())
        self.assertFalse(ReplenishmentAlert.objects.exists())

    def test_maximum_representable_amount(self):
        maximum = Decimal("999999999999999999.999999")
        self.assertEqual(_round_packages(maximum, Decimal("0.000001")), maximum)

    def test_existing_pending_and_approval_share_uncovered_need(self):
        from .services import create_request
        self.configure("4500", "5000")
        prep = self.prepare()
        approved = ReplenishmentRequest.objects.get()
        review_request(request_id=approved.pk, organization_id=self.org.pk, actor=self.responsable, status=Status.APPROVED)
        pending = create_request(organization_id=self.org.pk, material_id=self.water.pk, presentation_id=self.pack.pk,
                                 quantity=Decimal("1000"), consumption_id=prep.consumptions.get(material=self.water).pk,
                                 actor=self.responsable)
        self.prepare()
        pending.refresh_from_db()
        self.assertEqual(pending.suggested_quantity, Decimal("500"))
        alert = ReplenishmentAlert.objects.get()
        self.assertEqual(alert.approved_request_id, approved.pk)
        self.assertEqual(alert.additional_quantity, pending.suggested_quantity)
        self.assertEqual(ReplenishmentRequest.objects.count(), 2)

    def test_late_failure_rolls_back_alert_and_consumption(self):
        self.configure("4500", "5000")
        self.prepare()
        approved = ReplenishmentRequest.objects.get()
        review_request(request_id=approved.pk, organization_id=self.org.pk, actor=self.responsable, status=Status.APPROVED)
        syrup_pack = CommercialPresentation.objects.create(material=self.syrup, name="Depósito de sirope", code="deposito",
                                                           package_quantity=Decimal("600000000000000000"), package_unit=self.ml)
        self.configure("100", "999999999999999999.999999", material=self.syrup, pack=syrup_pack)
        tracked = (Preparation, PreparationRequest, PreparationConsumption, InventoryMovement, RequestEvent,
                   ReplenishmentRequest, ReplenishmentAlert)
        before = [model.objects.count() for model in tracked]
        with self.assertRaises(ValidationError):
            self.prepare()
        self.assertEqual([model.objects.count() for model in tracked], before)
