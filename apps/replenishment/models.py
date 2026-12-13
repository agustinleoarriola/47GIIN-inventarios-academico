"""Solicitudes internas y registro de eventos que solo escriben los servicios."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.units.fields import ExactDecimalField


def amount(**options):
    return ExactDecimalField(max_digits=24, decimal_places=6, **options)


class Authorship(models.TextChoices):
    USER = "user", "Usuario"
    SYSTEM = "system", "Sistema de reposición"


class Status(models.TextChoices):
    PENDING = "pending", "Pendiente"
    APPROVED = "approved", "Aprobada"
    REJECTED = "rejected", "Rechazada"


class HistoryQuerySet(models.QuerySet):
    def _deny(self, *args, **kwargs):
        raise ValidationError("Utiliza los servicios de solicitudes de reposición.")

    update = bulk_update = bulk_create = delete = _deny


class HistoricalRecord(models.Model):
    objects = HistoryQuerySet.as_manager()

    class Meta:
        abstract = True
        base_manager_name = "objects"

    def save(self, *args, **kwargs):
        raise ValidationError("Utiliza los servicios de solicitudes de reposición.")

    def delete(self, *args, **kwargs):
        raise ValidationError("El historial de reposición se conserva.")


class ReplenishmentRequest(HistoricalRecord):
    version = models.PositiveIntegerField(default=1)
    organization = models.ForeignKey("access.Organization", on_delete=models.PROTECT)
    material = models.ForeignKey("catalog.RawMaterial", on_delete=models.PROTECT)
    presentation = models.ForeignKey("catalog.CommercialPresentation", on_delete=models.PROTECT)
    base_unit = models.ForeignKey("units.Unit", on_delete=models.PROTECT, related_name="+")
    package_unit = models.ForeignKey("units.Unit", on_delete=models.PROTECT, related_name="+")
    presentation_code = models.CharField(max_length=64)
    presentation_name = models.CharField(max_length=120)
    package_quantity = amount()
    base_quantity_per_package = amount()
    suggested_quantity = amount()
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    origin_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    authorship = models.CharField(max_length=6, choices=Authorship.choices, default=Authorship.USER)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    reviewed_at = models.DateTimeField(null=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")

    class Meta(HistoricalRecord.Meta):
        constraints = [
            models.CheckConstraint(condition=Q(authorship=Authorship.USER, created_by__isnull=False)
                                   | Q(authorship=Authorship.SYSTEM, created_by__isnull=True), name="request_authorship"),
            models.UniqueConstraint(fields=("organization", "material"), condition=Q(status=Status.PENDING),
                                    name="one_pending_request_per_material"),
            models.CheckConstraint(condition=Q(suggested_quantity__gt=0, package_quantity__gt=0,
                                                base_quantity_per_package__gt=0), name="request_positive_quantities"),
            models.CheckConstraint(condition=Q(status=Status.PENDING, reviewed_by__isnull=True, reviewed_at__isnull=True)
                                   | Q(status__in=[Status.APPROVED, Status.REJECTED], reviewed_by__isnull=False,
                                       reviewed_at__isnull=False), name="request_consistent_review"),
        ]


class RequestEvent(HistoricalRecord):
    class Kind(models.TextChoices):
        CREATED = "created", "Creación"
        QUANTITY = "quantity", "Cambio de cantidad"
        REVIEW = "review", "Revisión"

    version = models.PositiveIntegerField()
    request = models.ForeignKey(ReplenishmentRequest, on_delete=models.PROTECT, related_name="events")
    kind = models.CharField(max_length=8, choices=Kind.choices)
    authorship = models.CharField(max_length=6, choices=Authorship.choices, default=Authorship.USER)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    occurred_at = models.DateTimeField()
    consumption = models.ForeignKey("preparations.PreparationConsumption", on_delete=models.PROTECT, null=True)
    previous_quantity = amount(null=True)
    new_quantity = amount()
    previous_status = models.CharField(max_length=8, choices=Status.choices, blank=True)
    new_status = models.CharField(max_length=8, choices=Status.choices)

    class Meta(HistoricalRecord.Meta):
        ordering = ("pk",)
        constraints = [
            models.CheckConstraint(condition=Q(authorship=Authorship.USER, actor__isnull=False)
                                   | Q(authorship=Authorship.SYSTEM, actor__isnull=True, kind__in=["created", "quantity"]),
                                   name="request_event_authorship"),
            models.UniqueConstraint(fields=("request", "version"), name="unique_request_event_version"),
            models.UniqueConstraint(fields=("request", "consumption"), name="request_consumption_used_once"),
        ]


class ReplenishmentAlert(HistoricalRecord):
    """Necesidad adicional expresada en unidad base para revisión posterior."""
    approved_request = models.ForeignKey(ReplenishmentRequest, on_delete=models.PROTECT, related_name="alerts")
    consumption = models.OneToOneField("preparations.PreparationConsumption", on_delete=models.PROTECT)
    additional_quantity = amount()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta(HistoricalRecord.Meta):
        constraints = [
            models.CheckConstraint(condition=Q(additional_quantity__gt=0), name="alert_positive_quantity"),
        ]


class AlertReview(HistoricalRecord):
    alert = models.OneToOneField(ReplenishmentAlert, on_delete=models.PROTECT, related_name="review")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reviewed_at = models.DateTimeField(auto_now_add=True)
    separate_request = models.OneToOneField(ReplenishmentRequest, on_delete=models.PROTECT, null=True)
