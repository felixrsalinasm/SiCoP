from apps.historial.utils import cambios_formulario, registrar_accion
from apps.historial.mixins import EliminacionSeguraMixin
from pathlib import Path

from django.shortcuts import redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.http import FileResponse, Http404, HttpResponse
import csv
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.db.models import Q
from django.utils import timezone
from django.contrib import messages
from .models import CatTipoNombramiento, Nombramiento, NombramientoProfesor, ProgramaNombramiento
from .forms import FormularioTipoNombramiento, FormularioNombramiento, FormularioNombramientoProfesor, FormularioNombramientoPrograma
from apps.cuentas.decoradores import grupo_requerido
from django.db import IntegrityError

GRUPOS_LECTURA = ('Administrador', 'Coordinador', 'Secretaria')
GRUPOS_ESCRITURA = ('Administrador', 'Secretaria')
GRUPOS_ADMIN = ('Administrador',)


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class ListaTiposNombramiento(ListView):
    model = CatTipoNombramiento
    paginate_by = 20
    template_name = 'nombramientos/lista_tipos.html'
    context_object_name = 'tipos'


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class CrearTipoNombramiento(CreateView):
    model = CatTipoNombramiento
    form_class = FormularioTipoNombramiento
    template_name = 'nombramientos/form_tipo.html'
    success_url = reverse_lazy('nombramientos:lista_tipos')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'CREAR', 'TipoNombramiento', f'Crear registro: {self.object}')
        messages.success(self.request, 'Tipo de nombramiento creado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EditarTipoNombramiento(UpdateView):
    model = CatTipoNombramiento
    form_class = FormularioTipoNombramiento
    template_name = 'nombramientos/form_tipo.html'
    success_url = reverse_lazy('nombramientos:lista_tipos')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'TipoNombramiento', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Tipo de nombramiento actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarTipoNombramiento(EliminacionSeguraMixin, DeleteView):
    model = CatTipoNombramiento
    template_name = 'nombramientos/confirmar_eliminar.html'
    success_url = reverse_lazy('nombramientos:lista_tipos')

    modulo_historial = 'TipoNombramiento'
    mensaje_exito = 'Tipo de nombramiento eliminado correctamente.'


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaNombramientos(ListView):
    model = Nombramiento
    template_name = 'nombramientos/lista_nombramientos.html'
    context_object_name = 'nombramientos'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related('profesor__persona', 'tipo')
        origen = self.request.GET.get('origen')
        estado = self.request.GET.get('estado')
        if origen:
            qs = qs.filter(tipo__origen=origen)
        if estado == 'vigente':
            qs = qs.filter(Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=timezone.now().date()))
        elif estado == 'vencido':
            qs = qs.filter(fecha_fin__lt=timezone.now().date())
        return qs


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class DetalleNombramiento(DetailView):
    model = Nombramiento
    template_name = 'nombramientos/detalle_nombramiento.html'
    context_object_name = 'nombramiento'


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class DescargarArchivoNombramiento(View):
    """Entrega el oficio solo a usuarios con permiso.

    Los archivos no se publican en /media/: así un oficio no puede abrirse con
    solo conocer o adivinar su dirección.
    """
    def get(self, request, pk):
        nombramiento = get_object_or_404(Nombramiento, pk=pk)
        if not nombramiento.archivo:
            raise Http404('El nombramiento no tiene archivo adjunto.')
        try:
            archivo = nombramiento.archivo.open('rb')
        except FileNotFoundError:
            raise Http404('No se encontró el archivo.')
        nombre = Path(nombramiento.archivo.name).name
        return FileResponse(archivo, as_attachment=False, filename=nombre, content_type='application/pdf')


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class VistaExportarNombramientosCSV(View):
    def get(self, request, *args, **kwargs):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="nombramientos_CIC.csv"'
        response.write(u'\ufeff'.encode('utf8'))
        writer = csv.writer(response)
        writer.writerow(['Profesor', 'Tipo', 'Origen', 'Clave', 'Fecha de inicio', 'Vigente'])
        for nom in Nombramiento.objects.select_related('tipo', 'profesor__persona').all():
            prof_nombre = nom.profesor.persona.nombre_completo if nom.profesor else '-'
            writer.writerow([
                prof_nombre,
                nom.tipo.nombramiento,
                nom.tipo.get_origen_display(),
                nom.clave,
                nom.fecha_inicio,
                'Si' if nom.vigente else 'No'
            ])
        return response


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class CrearNombramiento(CreateView):
    model = Nombramiento
    form_class = FormularioNombramiento
    template_name = 'nombramientos/form_nombramiento.html'
    success_url = reverse_lazy('nombramientos:lista_nombramientos')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'CREAR', 'Nombramiento', f'Crear registro: {self.object}')
        messages.success(self.request, 'Nombramiento creado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class EditarNombramiento(UpdateView):
    model = Nombramiento
    form_class = FormularioNombramiento
    template_name = 'nombramientos/form_nombramiento.html'
    success_url = reverse_lazy('nombramientos:lista_nombramientos')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'Nombramiento', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Nombramiento actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarNombramiento(EliminacionSeguraMixin, DeleteView):
    model = Nombramiento
    template_name = 'nombramientos/confirmar_eliminar.html'
    success_url = reverse_lazy('nombramientos:lista_nombramientos')

    modulo_historial = 'Nombramiento'
    mensaje_exito = 'Nombramiento eliminado correctamente.'


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class AsignarNombramientoProfesor(CreateView):
    model = NombramientoProfesor
    form_class = FormularioNombramientoProfesor
    template_name = 'nombramientos/form_asignar_profesor.html'

    def get_success_url(self):
        return reverse_lazy('nombramientos:detalle_nombramiento', kwargs={'pk': self.object.nombramiento.pk})

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            registrar_accion(self.request, 'CREAR', 'NombramientoProfesor', f'Crear registro: {self.object}')
            return response
        except IntegrityError:
            form.add_error(None, 'Este profesor ya tiene asignado este nombramiento.')
            return self.form_invalid(form)


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarNombramientoProfesor(EliminacionSeguraMixin, DeleteView):
    model = NombramientoProfesor
    template_name = 'nombramientos/confirmar_eliminar.html'

    def get_success_url(self):
        return reverse_lazy('nombramientos:detalle_nombramiento', kwargs={'pk': self.object.nombramiento.pk})

    modulo_historial = 'NombramientoProfesor'
    mensaje_exito = 'Vinculación eliminada correctamente.'


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class AsignarNombramientoPrograma(CreateView):
    model = ProgramaNombramiento
    form_class = FormularioNombramientoPrograma
    template_name = 'nombramientos/form_asignar_programa.html'

    def get_success_url(self):
        return reverse_lazy('nombramientos:detalle_nombramiento', kwargs={'pk': self.object.nombramiento.pk})

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            registrar_accion(self.request, 'CREAR', 'NombramientoPrograma', f'Crear registro: {self.object}')
            return response
        except IntegrityError:
            form.add_error(None, 'Este programa ya tiene asignado este nombramiento.')
            return self.form_invalid(form)


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarNombramientoPrograma(EliminacionSeguraMixin, DeleteView):
    model = ProgramaNombramiento
    template_name = 'nombramientos/confirmar_eliminar.html'

    def get_success_url(self):
        return reverse_lazy('nombramientos:detalle_nombramiento', kwargs={'pk': self.object.nombramiento.pk})

    modulo_historial = 'NombramientoPrograma'
    mensaje_exito = 'Vinculación eliminada correctamente.'
