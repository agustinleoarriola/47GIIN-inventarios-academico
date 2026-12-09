"""Pruebas de aceptación PT-I1-01 a PT-I1-05 y membresía inactiva."""
import secrets

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Organization, OrganizationMembership


class AccessAcceptanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.organization = Organization.objects.create(code="i1-demo", display_name="Organización ficticia")
        cls.passwords = {}
        cls.users = {}
        profiles = {
            "bartender": OrganizationMembership.Profile.BARTENDER,
            "responsable": OrganizationMembership.Profile.RESPONSABLE,
            "administracion": OrganizationMembership.Profile.ADMINISTRACION,
        }
        User = get_user_model()
        for role, profile in profiles.items():
            password = secrets.token_urlsafe(24)
            user = User.objects.create_user(username=f"test_{role}", password=password)
            OrganizationMembership.objects.create(organization=cls.organization, user=user, profile=profile)
            cls.passwords[role] = password
            cls.users[role] = user

    def test_pt_i1_01_valid_login(self):
        response = self.client.post(reverse("login"), {"username": "test_responsable", "password": self.passwords["responsable"]})
        self.assertRedirects(response, reverse("access:protected_test"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("access:protected_test")).status_code, 200)

    def test_pt_i1_02_invalid_credentials_do_not_authenticate(self):
        response = self.client.post(reverse("login"), {"username": "test_responsable", "password": "incorrecta"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_pt_i1_03_bartender_is_denied_by_server(self):
        self.client.force_login(self.users["bartender"])
        self.assertEqual(self.client.get(reverse("access:protected_test")).status_code, 403)

    def test_pt_i1_04_responsable_and_administration_are_allowed(self):
        for role in ("responsable", "administracion"):
            with self.subTest(profile=role):
                self.client.force_login(self.users[role])
                response = self.client.get(reverse("access:protected_test"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Consultar catálogo de materias primas")
                self.assertContains(response, "Consultar recetas")
                self.assertNotContains(response, "fictici")
                self.client.logout()

    def test_logout_ends_the_authenticated_session(self):
        self.client.force_login(self.users["responsable"])
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"), fetch_redirect_response=False)
        protected = self.client.get(reverse("access:protected_test"))
        self.assertEqual(protected.status_code, 302)

    def test_pt_i1_05_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("access:protected_test"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('access:protected_test')}", fetch_redirect_response=False)

    def test_inactive_membership_does_not_grant_access(self):
        OrganizationMembership.objects.filter(user=self.users["responsable"]).update(is_active=False)
        self.client.force_login(self.users["responsable"])
        self.assertEqual(self.client.get(reverse("access:protected_test")).status_code, 403)

    def test_inactive_organization_does_not_grant_access(self):
        self.organization.is_active = False
        self.organization.save(update_fields=["is_active"])
        self.client.force_login(self.users["responsable"])
        self.assertEqual(self.client.get(reverse("access:protected_test")).status_code, 403)

