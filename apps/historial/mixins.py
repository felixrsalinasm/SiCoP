"""Comportamiento común para dar de baja y eliminar registros.

- BajaLogicaMixin: el registro no se borra; se marca como inactivo (baja lógica).
  Se usa en profesores, alumnos, programas, coordinadores, directores y comités,
  porque forman parte del expediente académico.
- EliminacionSeguraMixin: borra el registro, pero antes revisa que no tenga
  dependencias y guarda una copia completa de sus datos en el historial.
"""
import json

from django.contrib import messages
from django.core import serializers
from django.db.models import ProtectedError
from django.http import HttpResponseRedirect

from .utils import registrar_accion


def instantanea(objeto):
    """Copia serializable de todos los campos del objeto."""
    datos = json.loads(serializers.serialize('json', [objeto]))[0]
    return {'modelo': datos['model'], 'id': datos['pk'], 'campos': datos['fields']}


class BajaLogicaMixin:
    """Para DeleteView: en lugar de borrar, aplica la baja y la registra."""
    modulo_historial = ''
    mensaje_exito = 'Registro dado de baja correctamente.'
    mensaje_ya_inactivo = 'Este registro ya estaba dado de baja.'

    def esta_activo(self, objeto):
        raise NotImplementedError

    def dar_de_baja(self, objeto):
        raise NotImplementedError

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['es_baja'] = True
        contexto['ya_inactivo'] = not self.esta_activo(self.object)
        return contexto

    def form_valid(self, form):
        objeto = self.object
        destino = self.get_success_url()
        if not self.esta_activo(objeto):
            messages.info(self.request, self.mensaje_ya_inactivo)
            return HttpResponseRedirect(destino)
        self.dar_de_baja(objeto)
        registrar_accion(self.request, 'BAJA', self.modulo_historial, f'Baja: {objeto}')
        messages.success(self.request, self.mensaje_exito)
        return HttpResponseRedirect(destino)


class EliminacionSeguraMixin:
    """Para DeleteView: valida dependencias y conserva una copia de los datos."""
    modulo_historial = ''
    mensaje_exito = 'Registro eliminado correctamente.'
    mensaje_protegido = (
        'No se puede eliminar porque hay otros registros que dependen de él.'
    )

    def motivo_para_no_eliminar(self, objeto):
        """Devuelve un texto si el objeto no debe eliminarse; None si se puede."""
        return None

    def form_valid(self, form):
        objeto = self.object
        destino = self.get_success_url()
        motivo = self.motivo_para_no_eliminar(objeto)
        if motivo:
            messages.error(self.request, motivo)
            return HttpResponseRedirect(destino)

        datos = instantanea(objeto)
        descripcion = f'Eliminar registro: {objeto}'
        try:
            objeto.delete()
        except ProtectedError:
            messages.error(self.request, self.mensaje_protegido)
            return HttpResponseRedirect(destino)

        registrar_accion(self.request, 'ELIMINAR', self.modulo_historial, descripcion, datos=datos)
        if self.mensaje_exito:
            messages.success(self.request, self.mensaje_exito)
        return HttpResponseRedirect(destino)
