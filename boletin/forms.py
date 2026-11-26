from django import forms
from noticias.models import Categoria


class PreferenciasForm(forms.Form):
    categorias = forms.ModelMultipleChoiceField(
        queryset=Categoria.objects.all(), required=False,
        widget=forms.CheckboxSelectMultiple, label='Tus temas de interés',
        help_text='Sin selección, la suscripción incluye todos los temas del canal.')
