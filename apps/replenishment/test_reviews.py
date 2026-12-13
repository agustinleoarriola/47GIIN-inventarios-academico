from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.access.models import OrganizationMembership
from .models import AlertReview, ReplenishmentAlert, ReplenishmentRequest, Status
from . import test_automatic


class ReviewTests(TestCase):
    prepare = test_automatic.AutomaticTests.prepare
    configure = test_automatic.AutomaticTests.configure

    @classmethod
    def setUpTestData(cls):
        test_automatic.AutomaticTests.setUpTestData.__func__(cls)
        cls.admin = get_user_model().objects.create_user("Elena")
        OrganizationMembership.objects.create(organization=cls.org, user=cls.admin, profile="administracion")

    def setUp(self):
        self.client.force_login(self.responsable)
        self.configure("4500", "5000")
        self.prepare()
        self.request = ReplenishmentRequest.objects.get()
        self.overview = reverse("replenishment:overview", args=[self.org.pk])
        self.decision = reverse("replenishment:decide_request", args=[self.org.pk, self.request.pk])

    def make_alert(self):
        self.assertRedirects(self.client.post(self.decision, {"status": "approved"}), self.overview)
        self.prepare()
        alert = ReplenishmentAlert.objects.get()
        return reverse("replenishment:decide_alert", args=[self.org.pk, alert.pk])

    def test_explicit_residual_review_and_retry(self):
        url = self.make_alert()
        self.assertContains(self.client.get(self.overview), "Necesidad adicional")
        for _ in range(2):
            self.assertRedirects(self.client.post(url, {"decision": "separate", "quantity": "9999"}), self.overview)
        separate = AlertReview.objects.get().separate_request
        self.assertEqual(separate.suggested_quantity, Decimal("500"))
        self.assertEqual(separate.created_by, self.responsable)
        self.request.refresh_from_db()
        self.assertEqual((self.request.status, self.request.suggested_quantity), (Status.APPROVED, Decimal("1000")))
        self.assertEqual(self.request.events.count(), 2)
        self.assertEqual(ReplenishmentRequest.objects.count(), 2)

    def test_alerts_are_not_additive(self):
        first = self.make_alert()
        self.prepare()
        second = reverse("replenishment:decide_alert", args=[self.org.pk, ReplenishmentAlert.objects.latest("pk").pk])
        self.assertEqual(self.client.post(first, {"decision": "separate"}).status_code, 400)
        self.assertRedirects(self.client.post(second, {"decision": "separate"}), self.overview)
        self.assertEqual(self.client.post(first, {"decision": "separate"}).status_code, 400)
        self.assertRedirects(self.client.post(first, {"decision": "acknowledge"}), self.overview)
        self.assertEqual(ReplenishmentRequest.objects.count(), 2)
        self.assertEqual(AlertReview.objects.count(), 2)

    def test_organization_and_roles(self):
        url = self.make_alert()
        for user, read_status in ((self.admin, 200), (self.bartender, 403)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.overview).status_code, read_status)
            self.assertEqual(self.client.post(url, {"decision": "separate"}).status_code, 403)
            self.assertEqual(self.client.post(self.decision, {"status": "rejected"}).status_code, 403)
        self.client.force_login(self.foreign_bartender)
        self.assertEqual(self.client.get(self.overview).status_code, 404)
        self.assertEqual(self.client.post(url, {"decision": "acknowledge"}).status_code, 404)
        self.assertFalse(AlertReview.objects.exists())

    def test_terminal_request_cannot_be_reopened(self):
        self.assertEqual(self.client.get(self.decision).status_code, 405)
        self.assertRedirects(self.client.post(self.decision, {"status": "rejected"}), self.overview)
        self.assertEqual(self.client.post(self.decision, {"status": "approved"}).status_code, 400)
        self.assertEqual(self.request.events.count(), 2)
