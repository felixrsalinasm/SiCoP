from django import forms

from apps.cuentas.archivos import validar_pdf
from apps.cuentas.etiquetas import EtiquetasMixin
from .models import CatTipoNombramiento, Nombramiento, NombramientoProfesor, ProgramaNombramiento


class FormularioTipoNombramiento(EtiquetasMixin, forms.ModelForm):
    class Meta:
        model = CatTipoNombramiento
        fields = ['nombramiento', 'origen', 'descripcion']


class FormularioNombramiento(EtiquetasMixin, forms.ModelForm):
    class Meta:
        model = Nombramiento
        fields = ['profesor', 'tipo', 'clave', 'fecha_inicio', 'fecha_fin',
                  'fecha_emision', 'fecha_vencimiento', 'observaciones', 'archivo']
        widgets = {
            'fecha_inicio': forms.DateInput(attrs={'type': 'date'}),
            'fecha_fin': forms.DateInput(attrs={'type': 'date'}),
            'fecha_emision': forms.DateInput(attrs={'type': 'date'}),
            'fecha_vencimiento': forms.DateInput(attrs={'type': 'date'}),
            'archivo': forms.ClearableFileInput(attrs={'accept': '.pdf,application/pdf'}),
        }
        help_texts = {'archivo': 'PDF, máximo 5 MB.'}

    def clean_archivo(self):
        return validar_pdf(self.cleaned_data.get('archivo'))


class FormularioNombramientoProfesor(EtiquetasMixin, forms.ModelForm):
    class Meta:
        model = NombramientoProfesor
        fields = ['profesor', 'nombramiento']


class FormularioNombramientoPrograma(EtiquetasMixin, forms.ModelForm):
    class Meta:
        model = ProgramaNombramiento
        fields = ['programa', 'nombramiento']
