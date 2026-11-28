from django import forms

from apps.cuentas.etiquetas import EtiquetasMixin
from .models import Laboratorio, Programa, Coordinador


class FormularioLaboratorio(EtiquetasMixin, forms.ModelForm):
    class Meta:
        model = Laboratorio
        fields = ['nombre', 'siglas', 'jefe']


class FormularioPrograma(EtiquetasMixin, forms.ModelForm):
    # Si se escribe una URL sin esquema, se completa con https:// (comportamiento de Django 6).
    url_doc_base = forms.URLField(required=False, max_length=200, assume_scheme='https')

    class Meta:
        model = Programa
        fields = ['nombre', 'siglas', 'nivel', 'duracion_maxima_meses', 'url_doc_base', 'fecha_creacion', 'activo']
        widgets = {
            'fecha_creacion': forms.DateInput(attrs={'type': 'date'}),
        }


class FormularioCoordinador(EtiquetasMixin, forms.ModelForm):
    class Meta:
        model = Coordinador
        fields = ['profesor', 'programa', 'fecha_inicio']
        widgets = {
            'fecha_inicio': forms.DateInput(attrs={'type': 'date'}),
        }
