from apps.historial.utils import cambios_formulario, registrar_accion
from apps.historial.mixins import BajaLogicaMixin, EliminacionSeguraMixin
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View
from django.urls import reverse_lazy, reverse
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.contrib import messages
from django.db.models import Q
from django.db import IntegrityError
from django.core.exceptions import ValidationError
from .models import Tesis, DirectorTesis, ComiteTutorial, JuradoExamen
from .forms import FormularioTesis, FormularioDirectorTesis, FormularioComiteTutorial, FormularioJuradoExamen
from apps.cuentas.alcance import (
    es_coordinador_limitado, filtrar_por_tesis, profesor_de, programas_coordinados, tesis_visibles,
)
from apps.cuentas.decoradores import grupo_requerido
from apps.cuentas.etiquetas import EtiquetasVistaMixin

GRUPOS_LECTURA = ('Administrador', 'Coordinador', 'Secretaria', 'Profesor')
GRUPOS_ESCRITURA = ('Administrador', 'Secretaria')
GRUPOS_ADMIN = ('Administrador',)
GRUPOS_TODOS = ('Administrador', 'Coordinador', 'Secretaria', 'Profesor')


def jurados_visibles(usuario, consulta):
    """Jurados de los alumnos cuyas tesis puede ver el usuario, más aquellos en los que participa."""
    from apps.cuentas.alcance import acceso_total
    if acceso_total(usuario):
        return consulta
    if es_coordinador_limitado(usuario):
        return consulta.filter(estudiante__programa__in=programas_coordinados(usuario))
    profesor = profesor_de(usuario)
    alumnos = tesis_visibles(usuario).values('alumno')
    if profesor is None:
        return consulta.filter(estudiante__in=alumnos)
    return consulta.filter(Q(estudiante__in=alumnos) | Q(profesor=profesor)).distinct()


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaTesis(ListView):
    model = Tesis
    template_name = 'tesis/lista_tesis.html'
    context_object_name = 'tesis_lista'
    paginate_by = 20

    def get_queryset(self):
        qs = tesis_visibles(self.request.user, super().get_queryset().select_related('alumno__persona', 'programa'))
        estado = self.request.GET.get('estado')
        q = self.request.GET.get('q', '')
        if estado:
            qs = qs.filter(estado=estado)
        if q:
            qs = qs.filter(titulo__icontains=q)
        return qs


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class DetalleTesis(DetailView):
    model = Tesis
    template_name = 'tesis/detalle_tesis.html'
    context_object_name = 'tesis'

    def get_queryset(self):
        return tesis_visibles(self.request.user, super().get_queryset())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['directores'] = self.object.directores.select_related('profesor__persona').filter(activo=True)
        context['comite'] = self.object.comite_tutorial.select_related('profesor__persona').filter(activo=True)
        return context


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class CrearTesis(CreateView):
    model = Tesis
    form_class = FormularioTesis
    template_name = 'tesis/form_tesis.html'
    success_url = reverse_lazy('tesis:lista_tesis')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'CREAR', 'Tesis', f'Crear registro: {self.object}')
        messages.success(self.request, 'Tesis registrada correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class EditarTesis(UpdateView):
    model = Tesis
    form_class = FormularioTesis
    template_name = 'tesis/form_tesis.html'
    success_url = reverse_lazy('tesis:lista_tesis')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'Tesis', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Tesis actualizada correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarTesis(EliminacionSeguraMixin, DeleteView):
    model = Tesis
    template_name = 'tesis/confirmar_eliminar.html'
    success_url = reverse_lazy('tesis:lista_tesis')

    modulo_historial = 'Tesis'
    mensaje_exito = 'Tesis eliminada correctamente.'

    def motivo_para_no_eliminar(self, objeto):
        if objeto.directores.exists() or objeto.comite_tutorial.exists():
            return ('La tesis ya tiene directores o comité tutorial registrados; '
                    'se conserva como parte del expediente del alumno.')
        return None


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaDirectoresTesis(ListView):
    model = DirectorTesis
    template_name = 'tesis/lista_directores.html'
    context_object_name = 'directores'
    paginate_by = 20

    def get_queryset(self):
        qs = filtrar_por_tesis(self.request.user, super().get_queryset().select_related(
            'tesis__alumno__persona', 'profesor__persona', 'tesis__programa'))
        estado = self.request.GET.get('estado')
        if estado == 'activo':
            qs = qs.filter(activo=True)
        elif estado == 'inactivo':
            qs = qs.filter(activo=False)
        return qs.order_by('-fecha_asignacion')


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class AsignarDirectorTesis(CreateView):
    model = DirectorTesis
    form_class = FormularioDirectorTesis
    template_name = 'tesis/form_director.html'
    success_url = reverse_lazy('tesis:lista_directores')

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            registrar_accion(self.request, 'CREAR', 'DirectorTesis', f'Crear registro: {self.object}')
            messages.success(self.request, 'Director asignado correctamente.')
            return response
        except IntegrityError:
            form.add_error(None, 'Este profesor ya dirige esta tesis.')
            return self.form_invalid(form)


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class EditarDirectorTesis(EtiquetasVistaMixin, UpdateView):
    model = DirectorTesis
    fields = ['tipo_direccion', 'fecha_termino', 'activo']
    template_name = 'tesis/form_director.html'
    success_url = reverse_lazy('tesis:lista_directores')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'DirectorTesis', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Director actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarDirectorTesis(BajaLogicaMixin, DeleteView):
    model = DirectorTesis
    template_name = 'tesis/confirmar_eliminar.html'
    success_url = reverse_lazy('tesis:lista_directores')

    modulo_historial = 'DirectorTesis'
    mensaje_exito = 'Director dado de baja con fecha de término de hoy.'

    def esta_activo(self, objeto):
        return objeto.activo

    def dar_de_baja(self, objeto):
        objeto.activo = False
        objeto.fecha_termino = objeto.fecha_termino or timezone.localdate()
        objeto.save(update_fields=['activo', 'fecha_termino', 'actualizado_en'])


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaComiteTutorial(ListView):
    model = ComiteTutorial
    template_name = 'tesis/lista_comite.html'
    context_object_name = 'comites'
    paginate_by = 20

    def get_queryset(self):
        qs = filtrar_por_tesis(self.request.user, super().get_queryset().select_related(
            'tesis__alumno__persona', 'profesor__persona'))
        estado = self.request.GET.get('estado')
        if estado == 'activo':
            qs = qs.filter(activo=True)
        elif estado == 'inactivo':
            qs = qs.filter(activo=False)
        return qs.order_by('-fecha_asignacion')


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class AsignarComiteTutorial(CreateView):
    model = ComiteTutorial
    form_class = FormularioComiteTutorial
    template_name = 'tesis/form_comite.html'
    success_url = reverse_lazy('tesis:lista_comite')

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            registrar_accion(self.request, 'CREAR', 'ComiteTutorial', f'Crear registro: {self.object}')
            messages.success(self.request, 'Miembro de comité asignado correctamente.')
            return response
        except IntegrityError:
            form.add_error(None, 'Este profesor ya es miembro del comité tutorial de esta tesis.')
            return self.form_invalid(form)


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class EditarComiteTutorial(EtiquetasVistaMixin, UpdateView):
    model = ComiteTutorial
    fields = ['rol', 'fecha_termino', 'activo']
    template_name = 'tesis/form_comite.html'
    success_url = reverse_lazy('tesis:lista_comite')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'ComiteTutorial', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Miembro de comité actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarComiteTutorial(BajaLogicaMixin, DeleteView):
    model = ComiteTutorial
    template_name = 'tesis/confirmar_eliminar.html'
    success_url = reverse_lazy('tesis:lista_comite')

    modulo_historial = 'ComiteTutorial'
    mensaje_exito = 'Miembro del comité dado de baja con fecha de término de hoy.'

    def esta_activo(self, objeto):
        return objeto.activo

    def dar_de_baja(self, objeto):
        objeto.activo = False
        objeto.fecha_termino = objeto.fecha_termino or timezone.localdate()
        objeto.save(update_fields=['activo', 'fecha_termino', 'actualizado_en'])


@method_decorator(grupo_requerido(*GRUPOS_LECTURA), name='dispatch')
class ListaJuradoExamen(ListView):
    model = JuradoExamen
    template_name = 'tesis/lista_jurado.html'
    context_object_name = 'jurados'
    paginate_by = 20

    def get_queryset(self):
        qs = jurados_visibles(self.request.user, super().get_queryset().select_related(
            'estudiante__persona', 'profesor__persona'))
        tipo_examen = self.request.GET.get('tipo_examen')
        resultado = self.request.GET.get('resultado')
        if tipo_examen:
            qs = qs.filter(tipo_examen=tipo_examen)
        if resultado:
            qs = qs.filter(resultado=resultado)
        return qs.order_by('-fecha_examen', 'estudiante')


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class AsignarJuradoExamen(CreateView):
    model = JuradoExamen
    form_class = FormularioJuradoExamen
    template_name = 'tesis/form_jurado.html'
    success_url = reverse_lazy('tesis:lista_jurado')

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
            registrar_accion(self.request, 'CREAR', 'JuradoExamen', f'Crear registro: {self.object}')
            messages.success(self.request, 'Jurado asignado correctamente.')
            return response
        except IntegrityError:
            form.add_error(None, 'Este profesor ya forma parte de este jurado.')
            return self.form_invalid(form)


@method_decorator(grupo_requerido(*GRUPOS_ESCRITURA), name='dispatch')
class EditarJuradoExamen(EtiquetasVistaMixin, UpdateView):
    model = JuradoExamen
    fields = ['rol', 'fecha_examen', 'resultado']
    template_name = 'tesis/form_jurado.html'
    success_url = reverse_lazy('tesis:lista_jurado')

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'JuradoExamen', f'Editar registro: {self.object}', datos=cambios_formulario(form))
        messages.success(self.request, 'Jurado actualizado correctamente.')
        return response


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class EliminarJuradoExamen(EliminacionSeguraMixin, DeleteView):
    model = JuradoExamen
    template_name = 'tesis/confirmar_eliminar.html'
    success_url = reverse_lazy('tesis:lista_jurado')

    modulo_historial = 'JuradoExamen'
    mensaje_exito = 'Miembro del jurado eliminado correctamente.'


@method_decorator(grupo_requerido(*GRUPOS_ADMIN), name='dispatch')
class RegistrarResultadoExamen(View):
    def get(self, request, pk):
        jurado_ref = get_object_or_404(JuradoExamen, pk=pk)
        grupo = JuradoExamen.objects.filter(estudiante=jurado_ref.estudiante, tipo_examen=jurado_ref.tipo_examen)
        return render(request, 'tesis/form_resultado.html', {'grupo': grupo, 'referencia': jurado_ref})

    def post(self, request, pk):
        jurado_ref = get_object_or_404(JuradoExamen, pk=pk)
        grupo = JuradoExamen.objects.filter(estudiante=jurado_ref.estudiante, tipo_examen=jurado_ref.tipo_examen)
        todos_aprobados = True
        for miembro in grupo:
            resultado_str = request.POST.get(f'resultado_{miembro.pk}')
            if resultado_str in [JuradoExamen.Resultado.APROBADO, JuradoExamen.Resultado.NO_APROBADO, JuradoExamen.Resultado.PENDIENTE]:
                miembro.resultado = resultado_str
                miembro.save()
            if miembro.resultado != JuradoExamen.Resultado.APROBADO:
                todos_aprobados = False
        if todos_aprobados:
            estudiante = jurado_ref.estudiante
            if estudiante.estado == 'ACTIVO':
                estudiante.estado = 'EGRESADO'
                estudiante.save()
                messages.success(request, 'Todos los sinodales aprobaron; el alumno ahora figura como «egresado».')
        else:
            messages.info(request, 'Se guardaron los resultados del jurado.')
        return redirect('tesis:lista_jurado')


@method_decorator(grupo_requerido(*GRUPOS_TODOS), name='dispatch')
class VistaEstudiantesDelProfesor(ListView):
    template_name = 'tesis/mis_estudiantes.html'
    context_object_name = 'directores'
    paginate_by = 20

    def get_queryset(self):
        usuario = self.request.user
        qs = DirectorTesis.objects.select_related(
            'tesis__alumno__persona', 'tesis__programa', 'profesor__persona'
        ).filter(activo=True)
        if es_coordinador_limitado(usuario):
            qs = qs.filter(tesis__programa__in=programas_coordinados(usuario))
        elif usuario.groups.filter(name='Profesor').exists() and not usuario.groups.filter(
            name__in=['Administrador', 'Coordinador', 'Secretaria']
        ).exists():
            if hasattr(usuario, 'persona') and hasattr(usuario.persona, 'profesor'):
                qs = qs.filter(profesor=usuario.persona.profesor)
            else:
                qs = qs.none()
        return qs.order_by('-fecha_asignacion')
