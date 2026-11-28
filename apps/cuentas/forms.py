from django import forms
from django.contrib.auth.forms import SetPasswordForm, UserCreationForm

from apps.personas.models import Persona

from .models import Usuario


class CampoPersona(forms.ModelChoiceField):
    def label_from_instance(self, persona):
        return f'{persona.nombre_completo} ({persona.email})'


def personas_disponibles(usuario=None):
    """Personas sin cuenta, más la que ya está vinculada al usuario que se edita."""
    consulta = Persona.objects.filter(usuario__isnull=True)
    if usuario is not None and hasattr(usuario, 'persona'):
        consulta = consulta | Persona.objects.filter(pk=usuario.persona.pk)
    return consulta.order_by('paterno', 'materno', 'nombres')


class _CamposComunes(forms.ModelForm):
    persona = CampoPersona(
        queryset=Persona.objects.none(), required=False, label='Persona vinculada',
        help_text='Necesaria para los profesores: así ven a sus estudiantes y su ficha.',
    )

    def clean(self):
        datos = super().clean()
        if datos.get('rol') == Usuario.Roles.PROFESOR and not datos.get('persona'):
            self.add_error('persona', 'Un usuario con el rol «Profesor» debe estar vinculado a una persona.')
        return datos

    def guardar_persona(self, usuario):
        persona_nueva = self.cleaned_data.get('persona')
        anterior = getattr(usuario, 'persona', None) if usuario.pk else None
        if anterior and anterior != persona_nueva:
            anterior.usuario = None
            anterior.save(update_fields=['usuario'])
        if persona_nueva and persona_nueva.usuario_id != usuario.pk:
            persona_nueva.usuario = usuario
            persona_nueva.save(update_fields=['usuario'])


class FormularioCrearUsuario(_CamposComunes, UserCreationForm):
    class Meta:
        model = Usuario
        fields = ['username', 'first_name', 'last_name', 'email', 'rol']
        labels = {'username': 'Usuario', 'first_name': 'Nombre(s)', 'last_name': 'Apellidos',
                  'email': 'Correo electrónico', 'rol': 'Rol'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['persona'].queryset = personas_disponibles()
        self.fields['email'].required = True


class FormularioEditarUsuario(_CamposComunes):
    class Meta:
        model = Usuario
        fields = ['first_name', 'last_name', 'email', 'rol']
        labels = {'first_name': 'Nombre(s)', 'last_name': 'Apellidos',
                  'email': 'Correo electrónico', 'rol': 'Rol'}

    def __init__(self, *args, editor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.editor = editor
        self.fields['persona'].queryset = personas_disponibles(self.instance)
        self.fields['email'].required = True
        if hasattr(self.instance, 'persona'):
            self.initial.setdefault('persona', self.instance.persona.pk)

    def clean_rol(self):
        rol = self.cleaned_data['rol']
        if self.editor and self.editor.pk == self.instance.pk and rol != Usuario.Roles.ADMIN:
            raise forms.ValidationError('No puedes quitarte a ti mismo el rol «Administrador».')
        return rol


class FormularioContrasena(SetPasswordForm):
    """Restablecimiento de contraseña por un administrador."""
