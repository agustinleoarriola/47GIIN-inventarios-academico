"""Modelos mínimos para organización y membresía de I1."""
from django.conf import settings
from django.db import models


class Organization(models.Model):
    code = models.SlugField(max_length=64, unique=True)
    display_name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("code",)
        verbose_name = "organización"
        verbose_name_plural = "organizaciones"

    def __str__(self):
        return self.display_name


class OrganizationMembership(models.Model):
    class Profile(models.TextChoices):
        BARTENDER = "bartender", "Bartender"
        RESPONSABLE = "responsable_barra", "Responsable de barra"
        ADMINISTRACION = "administracion", "Administración"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organization_memberships")
    profile = models.CharField(max_length=32, choices=Profile.choices)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("organization__code", "user__username")
        constraints = [models.UniqueConstraint(fields=("organization", "user"), name="uniq_membership_org_user")]
        verbose_name = "membresía de organización"
        verbose_name_plural = "membresías de organización"

    def __str__(self):
        return f"{self.user} — {self.organization} ({self.get_profile_display()})"

