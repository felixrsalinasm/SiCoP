from django.conf import settings

from .models import Registro


def obtener_ip(request):
    """IP del cliente para la bitácora.

    Por defecto se usa REMOTE_ADDR, que no puede falsificar el usuario. El encabezado
    X-Forwarded-For solo se toma en cuenta si CONFIAR_PROXY=True, es decir, cuando el
    sistema está detrás de un proxy propio (por ejemplo, Nginx) que reescribe ese
    encabezado. En cualquier otro caso, el cliente podría enviar una IP inventada.
    """
    if getattr(settings, 'CONFIAR_PROXY', False):
        reenviada = request.META.get('HTTP_X_FORWARDED_FOR', '')
        if reenviada:
            return reenviada.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def registrar_accion(request, accion, modulo, descripcion, datos=None):
    Registro.objects.create(
        usuario=request.user if request.user.is_authenticated else None,
        accion=accion,
        modulo=modulo,
        descripcion=descripcion[:255],
        ip=obtener_ip(request),
        datos=datos,
    )


def _como_texto(campo, valor):
    """Valor de un campo de formulario convertido a texto legible para la bitácora."""
    from django import forms
    from django.db import models

    if valor in (None, '', [], ()):
        return '—'
    if isinstance(valor, bool):
        return 'Sí' if valor else 'No'
    if isinstance(campo, forms.ModelChoiceField):
        if isinstance(valor, models.Model):
            return str(valor)
        objeto = campo.queryset.model._default_manager.filter(pk=valor).first()
        return str(objeto) if objeto else str(valor)
    if isinstance(campo, forms.ChoiceField):
        return str(dict(campo.choices).get(valor, valor))
    if hasattr(valor, 'strftime'):
        return valor.strftime('%d/%m/%Y')
    if hasattr(valor, 'name'):  # Archivos
        return str(valor.name).rsplit('/', 1)[-1]
    return str(valor)


def cambios_formulario(*formularios):
    """Lista de campos modificados en uno o varios formularios, con su valor anterior y nuevo.

    Se llama después de validar el formulario. Las contraseñas nunca se registran.
    """
    cambios = []
    for formulario in formularios:
        for nombre in formulario.changed_data:
            if 'password' in nombre:
                continue
            campo = formulario.fields[nombre]
            antes = _como_texto(campo, formulario.initial.get(nombre))
            despues = _como_texto(campo, formulario.cleaned_data.get(nombre))
            if antes != despues:
                cambios.append({'campo': str(campo.label or nombre), 'antes': antes, 'despues': despues})
    return {'cambios': cambios} if cambios else None
