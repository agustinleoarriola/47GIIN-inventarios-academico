"""Formularios de la gestión acotada de organizaciones de T18."""
from django import forms

from .models import Organization


class OrganizationCreateForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ("code", "display_name")
        labels = {"code": "Código", "display_name": "Nombre"}
        help_texts = {"code": "Identificador estable de la organización."}


class OrganizationUpdateForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ("display_name",)
        labels = {"display_name": "Nombre"}

