from apps.historial.utils import cambios_formulario, registrar_accion
from apps.historial.mixins import BajaLogicaMixin, EliminacionSeguraMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.contrib import messages
from .models import Laboratorio, Programa, Coordinador
from .forms import FormularioLaboratorio, FormularioPrograma, FormularioCoordinador
from apps.cuentas.alcance import filtrar_por_programa
from apps.cuentas.decoradores import grupo_requerido

GRUPOS_ADMIN = ('Administrador',)
# El Coordinador consulta programas, laboratorios y coordinadores, sin modificarlos.
GRUPOS_LECTURA = ('Administrador', 'Coordinador')


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaLaboratorios(ListView):
    model = Laboratorio
    paginate_by = 20
    template_name = 'programas/lista_laboratorios.html'
    context_object_name = 'laboratorios'


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class CrearLaboratorio(CreateView):
    model = Laboratorio
    form_class = FormularioLaboratorio
    template_name = 'programas/form_laboratorio.html'
    success_url = reverse_lazy('programas:lista_laboratorios')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'CREAR', 'Laboratorio', f'Crear registro: {self.object}')
        messages.success(self.request, 'Laboratorio creado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EditarLaboratorio(UpdateView):
    model = Laboratorio
    form_class = FormularioLaboratorio
    template_name = 'programas/form_laboratorio.html'
    success_url = reverse_lazy('programas:lista_laboratorios')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'Laboratorio', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Laboratorio actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarLaboratorio(EliminacionSeguraMixin, DeleteView):
    model = Laboratorio
    template_name = 'programas/confirmar_eliminar.html'
    success_url = reverse_lazy('programas:lista_laboratorios')

    modulo_historial = 'Laboratorio'
    mensaje_exito = 'Laboratorio eliminado correctamente.'

    def motivo_para_no_eliminar(self, objeto):
        if objeto.profesores.exists():
            return 'El laboratorio tiene profesores asignados. Reasígnalos antes de eliminarlo.'
        return None


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class DetalleLaboratorio(DetailView):
    model = Laboratorio
    template_name = 'programas/detalle_laboratorio.html'
    context_object_name = 'laboratorio'


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaProgramas(ListView):
    model = Programa
    paginate_by = 20
    template_name = 'programas/lista_programas.html'
    context_object_name = 'programas'

    def get_queryset(self):
        return filtrar_por_programa(self.request.user, super().get_queryset(), campo='pk')


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class DetallePrograma(DetailView):
    model = Programa
    template_name = 'programas/detalle_programa.html'
    context_object_name = 'programa'

    def get_queryset(self):
        return filtrar_por_programa(self.request.user, super().get_queryset(), campo='pk')


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class CrearPrograma(CreateView):
    model = Programa
    form_class = FormularioPrograma
    template_name = 'programas/form_programa.html'
    success_url = reverse_lazy('programas:lista_programas')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'CREAR', 'Programa', f'Crear registro: {self.object}')
        messages.success(self.request, 'Programa creado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EditarPrograma(UpdateView):
    model = Programa
    form_class = FormularioPrograma
    template_name = 'programas/form_programa.html'
    success_url = reverse_lazy('programas:lista_programas')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'Programa', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Programa actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarPrograma(BajaLogicaMixin, DeleteView):
    model = Programa
    template_name = 'programas/confirmar_eliminar.html'
    success_url = reverse_lazy('programas:lista_programas')

    modulo_historial = 'Programa'
    mensaje_exito = 'Programa dado de baja. Sus alumnos, tesis y coordinadores se conservan.'

    def esta_activo(self, objeto):
        return objeto.activo

    def dar_de_baja(self, objeto):
        objeto.activo = False
        objeto.save(update_fields=['activo', 'actualizado_en'])


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaCoordinadores(ListView):
    model = Coordinador
    paginate_by = 20
    template_name = 'programas/lista_coordinadores.html'
    context_object_name = 'coordinadores'

    def get_queryset(self):
        consulta = filtrar_por_programa(self.request.user, super().get_queryset())
        return consulta.order_by('programa', '-fecha_inicio')


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class AsignarCoordinador(CreateView):
    model = Coordinador
    form_class = FormularioCoordinador
    template_name = 'programas/form_coordinador.html'
    success_url = reverse_lazy('programas:lista_coordinadores')

    def form_valid(self, form):
        programa = form.cleaned_data['programa']
        coordinador_actual = Coordinador.objects.filter(programa=programa, fecha_fin__isnull=True).first()
        if coordinador_actual:
            coordinador_actual.fecha_fin = timezone.now().date()
            coordinador_actual.save()
        response = super().form_valid(form)
        registrar_accion(self.request, 'CREAR', 'Coordinador', f'Crear registro: {self.object}')
        messages.success(self.request, 'Coordinador asignado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EditarCoordinador(UpdateView):
    model = Coordinador
    form_class = FormularioCoordinador
    template_name = 'programas/form_coordinador.html'
    success_url = reverse_lazy('programas:lista_coordinadores')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'Coordinador', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Coordinador actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarCoordinador(BajaLogicaMixin, DeleteView):
    model = Coordinador
    template_name = 'programas/confirmar_eliminar.html'
    success_url = reverse_lazy('programas:lista_coordinadores')

    modulo_historial = 'Coordinador'
    mensaje_exito = 'Periodo del coordinador concluido con fecha de hoy.'
    mensaje_ya_inactivo = 'El periodo de este coordinador ya estaba concluido.'

    def esta_activo(self, objeto):
        return objeto.fecha_fin is None

    def dar_de_baja(self, objeto):
        objeto.fecha_fin = timezone.localdate()
        objeto.save(update_fields=['fecha_fin', 'actualizado_en'])
