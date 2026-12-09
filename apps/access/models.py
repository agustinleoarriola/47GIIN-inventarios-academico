"""Modelos mínimos para organización y membresía de I1."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class OrganizationQuerySet(models.QuerySet):
    def update(self, **kwargs):
        if "code" in kwargs:
            raise ValidationError("El código de una organización es estable y no se puede actualizar masivamente.")
        return super().update(**kwargs)

    def bulk_update(self, objs, fields, batch_size=None):
        objects = list(objs)
        if "code" in fields:
            persisted_codes = dict(
                self.model.objects.filter(pk__in=[obj.pk for obj in objects if obj.pk])
                .values_list("pk", "code")
            )
            if any(
                obj.pk in persisted_codes and persisted_codes[obj.pk] != obj.code
                for obj in objects
            ):
                raise ValidationError("El código de una organización es estable y no se puede actualizar masivamente.")
        return super().bulk_update(objects, fields, batch_size=batch_size)

    def delete(self):
        raise ValidationError("Las organizaciones se desactivan; no se pueden borrar físicamente.")


class Organization(models.Model):
    code = models.SlugField(max_length=64, unique=True)
    display_name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    objects = OrganizationQuerySet.as_manager()

    class Meta:
        ordering = ("code",)
        verbose_name = "organización"
        verbose_name_plural = "organizaciones"
        permissions = [("create_organization", "Can create organizations")]

    def save(self, *args, **kwargs):
        if self.pk:
            old_code = type(self).objects.filter(pk=self.pk).values_list("code", flat=True).first()
            if old_code is not None and old_code != self.code:
                raise ValidationError({"code": "El código es un identificador estable y no se puede modificar."})
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Las organizaciones se desactivan; no se pueden borrar físicamente.")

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

