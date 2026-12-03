import uuid
from django import forms
from apps.recipes.models import Recipe

class PreparationForm(forms.Form):
    recipe = forms.ModelChoiceField(queryset=Recipe.objects.none(), label="Receta")
    produced_quantity = forms.IntegerField(min_value=1, label="Cócteles preparados")
    idempotency_key = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid4)
    def __init__(self, *args, organization, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["recipe"].queryset = Recipe.objects.filter(organization=organization, is_active=True).order_by("name")
