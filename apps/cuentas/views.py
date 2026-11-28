from django.conf import settings
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q
from apps.personas.models import Profesor
from apps.programas.models import Programa
from apps.nombramientos.models import Nombramiento
from apps.tesis.models import DirectorTesis


class VistaLogin(LoginView):
    template_name = 'cuentas/login.html'

    def post(self, request, *args, **kwargs):
        from .bloqueo import esta_bloqueado
        if esta_bloqueado(request, request.POST.get('username')):
            formulario = self.get_form_class()(request)
            minutos = getattr(settings, 'LOGIN_MINUTOS_BLOQUEO', 15)
            return self.render_to_response(self.get_context_data(
                form=formulario, bloqueado=True, minutos_bloqueo=minutos,
            ))
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        from .bloqueo import registrar_fallo
        registrar_fallo(self.request, self.request.POST.get('username'))
        return super().form_invalid(form)

    def form_valid(self, form):
        from .bloqueo import limpiar_fallos
        limpiar_fallos(form.get_user().get_username())
        return super().form_valid(form)

    def get_success_url(self):
        usuario = self.request.user
        if usuario.es_profesor():
            if hasattr(usuario, 'persona') and hasattr(usuario.persona, 'profesor'):
                tiene_estudiantes = DirectorTesis.objects.filter(
                    profesor=usuario.persona.profesor, activo=True
                ).exists()
                if tiene_estudiantes:
                    return '/tesis/mis-estudiantes/'
                return f'/personas/profesores/{usuario.persona.profesor.pk}/'
            else:
                messages.warning(self.request, 'No tienes un perfil de profesor asociado en el sistema.')
                return '/dashboard/'
        return '/dashboard/'


class VistaLogout(LogoutView):
    next_page = '/cuentas/login/'


class VistaDashboard(LoginRequiredMixin, TemplateView):
    template_name = 'cuentas/dashboard.html'
    login_url = '/cuentas/login/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        usuario = self.request.user

        if hasattr(usuario, 'persona'):
            context['nombre_mostrar'] = usuario.persona.nombre_completo
        else:
            context['nombre_mostrar'] = usuario.username

        context['total_profesores_activos'] = Profesor.objects.filter(activo=True).count()

        from .alcance import es_coordinador_limitado, filtrar_por_programa, programas_coordinados
        if es_coordinador_limitado(usuario):
            context['programas_coordinados'] = list(programas_coordinados(usuario))
        context['programas_estudiantes'] = filtrar_por_programa(usuario, Programa.objects.all(), campo='pk').annotate(
            estudiantes_activos=Count('estudiantes', filter=Q(estudiantes__estado='ACTIVO'))
        ).filter(activo=True)

        context['total_nombramientos_vigentes'] = Nombramiento.objects.filter(
            Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=timezone.now().date())
        ).count()
        context['total_directores_activos'] = DirectorTesis.objects.filter(activo=True).count()

        if usuario.is_superuser or usuario.groups.filter(
            name__in=['Administrador', 'Coordinador', 'Secretaria']
        ).exists():
            from .avisos import avisos_nombramientos, avisos_plazos
            context['avisos_nombramientos'] = len(avisos_nombramientos())
            context['avisos_plazos'] = len(avisos_plazos(usuario=usuario))
            context['mostrar_avisos'] = True

        context['es_admin'] = usuario.groups.filter(name='Administrador').exists() or usuario.is_superuser
        context['es_secretaria'] = usuario.groups.filter(name='Secretaria').exists()
        context['es_profesor'] = usuario.groups.filter(name='Profesor').exists()

        return context


# ---------------------------------------------------------------------------
# Gestión de usuarios (solo Administrador)
# ---------------------------------------------------------------------------
from django.db import transaction
from django.db.models import Q as _Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import CreateView, DeleteView, FormView, ListView, UpdateView, View

from apps.historial.mixins import BajaLogicaMixin
from apps.historial.utils import cambios_formulario, registrar_accion

from .decoradores import grupo_requerido
from .forms import FormularioContrasena, FormularioCrearUsuario, FormularioEditarUsuario
from .grupos import asignar_grupo_por_rol
from .models import Usuario

SOLO_ADMIN = method_decorator(grupo_requerido('Administrador'), name='dispatch')


@SOLO_ADMIN
class ListaUsuarios(ListView):
    model = Usuario
    template_name = 'cuentas/lista_usuarios.html'
    context_object_name = 'usuarios'
    paginate_by = 20

    def get_queryset(self):
        consulta = Usuario.objects.select_related('persona').order_by('-is_active', 'username')
        texto = self.request.GET.get('q', '').strip()
        if texto:
            consulta = consulta.filter(
                _Q(username__icontains=texto) | _Q(first_name__icontains=texto)
                | _Q(last_name__icontains=texto) | _Q(email__icontains=texto)
            )
        rol = self.request.GET.get('rol')
        if rol:
            consulta = consulta.filter(rol=rol)
        return consulta

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['roles'] = Usuario.Roles.choices
        return contexto


@SOLO_ADMIN
class CrearUsuario(CreateView):
    model = Usuario
    form_class = FormularioCrearUsuario
    template_name = 'cuentas/form_usuario.html'
    success_url = reverse_lazy('cuentas:lista_usuarios')

    @transaction.atomic
    def form_valid(self, form):
        respuesta = super().form_valid(form)
        asignar_grupo_por_rol(self.object)
        form.guardar_persona(self.object)
        registrar_accion(self.request, 'CREAR', 'Usuario', f'Crear usuario: {self.object.username}')
        messages.success(self.request, f'Usuario {self.object.username} creado correctamente.')
        return respuesta


@SOLO_ADMIN
class EditarUsuario(UpdateView):
    model = Usuario
    form_class = FormularioEditarUsuario
    template_name = 'cuentas/form_usuario.html'
    success_url = reverse_lazy('cuentas:lista_usuarios')
    context_object_name = 'usuario_editado'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['editor'] = self.request.user
        return kwargs

    @transaction.atomic
    def form_valid(self, form):
        respuesta = super().form_valid(form)
        asignar_grupo_por_rol(self.object)
        form.guardar_persona(self.object)
        registrar_accion(self.request, 'EDITAR', 'Usuario', f'Editar usuario: {self.object.username}', datos=cambios_formulario(form))
        messages.success(self.request, f'Usuario {self.object.username} actualizado correctamente.')
        return respuesta


@SOLO_ADMIN
class RestablecerContrasena(FormView):
    form_class = FormularioContrasena
    template_name = 'cuentas/form_contrasena.html'
    success_url = reverse_lazy('cuentas:lista_usuarios')

    def dispatch(self, request, *args, **kwargs):
        self.usuario = get_object_or_404(Usuario, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.usuario
        return kwargs

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto['usuario_editado'] = self.usuario
        return contexto

    def form_valid(self, form):
        form.save()
        registrar_accion(self.request, 'EDITAR', 'Usuario', f'Restablecer contraseña: {self.usuario.username}')
        messages.success(self.request, f'Contraseña de {self.usuario.username} restablecida.')
        return super().form_valid(form)


@SOLO_ADMIN
class DesactivarUsuario(BajaLogicaMixin, DeleteView):
    model = Usuario
    template_name = 'cuentas/confirmar_desactivar.html'
    success_url = reverse_lazy('cuentas:lista_usuarios')
    context_object_name = 'usuario_editado'
    modulo_historial = 'Usuario'
    mensaje_exito = 'Usuario desactivado. Ya no podrá iniciar sesión.'
    mensaje_ya_inactivo = 'Este usuario ya estaba desactivado.'

    def esta_activo(self, objeto):
        return objeto.is_active

    def dar_de_baja(self, objeto):
        objeto.is_active = False
        objeto.save(update_fields=['is_active'])

    def form_valid(self, form):
        if self.object.pk == self.request.user.pk:
            messages.error(self.request, 'No puedes desactivar tu propia cuenta.')
            return HttpResponseRedirect(self.get_success_url())
        return super().form_valid(form)


@SOLO_ADMIN
class ReactivarUsuario(View):
    def post(self, request, pk):
        usuario = get_object_or_404(Usuario, pk=pk)
        if not usuario.is_active:
            usuario.is_active = True
            usuario.save(update_fields=['is_active'])
            registrar_accion(request, 'EDITAR', 'Usuario', f'Reactivar usuario: {usuario.username}')
            messages.success(request, f'Usuario {usuario.username} reactivado.')
        return HttpResponseRedirect(reverse('cuentas:lista_usuarios'))


@method_decorator(grupo_requerido('Administrador', 'Coordinador', 'Secretaria'), name='dispatch')
class VistaAvisos(TemplateView):
    template_name = 'cuentas/avisos.html'

    def get_context_data(self, **kwargs):
        from .avisos import (DIAS_ANTICIPACION_NOMBRAMIENTO, MESES_ANTICIPACION_PLAZO,
                             avisos_nombramientos, avisos_plazos)
        contexto = super().get_context_data(**kwargs)
        contexto['nombramientos'] = avisos_nombramientos()
        contexto['plazos'] = avisos_plazos(usuario=self.request.user)
        contexto['dias_nombramiento'] = DIAS_ANTICIPACION_NOMBRAMIENTO
        contexto['meses_plazo'] = MESES_ANTICIPACION_PLAZO
        return contexto


# ---------------------------------------------------------------------------
# Contraseña del propio usuario
# ---------------------------------------------------------------------------
from django.contrib.auth import views as auth_views


class CambiarContrasena(LoginRequiredMixin, auth_views.PasswordChangeView):
    template_name = 'cuentas/cambiar_contrasena.html'
    success_url = reverse_lazy('cuentas:dashboard')

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        registrar_accion(self.request, 'EDITAR', 'Usuario', f'Cambio de contraseña propia: {self.request.user.username}')
        messages.success(self.request, 'Tu contraseña se cambió correctamente.')
        return respuesta


class RecuperarContrasena(auth_views.PasswordResetView):
    template_name = 'cuentas/recuperar_contrasena.html'
    email_template_name = 'cuentas/correo_recuperar.txt'
    subject_template_name = 'cuentas/asunto_recuperar.txt'
    success_url = reverse_lazy('cuentas:password_reset_done')


class RecuperarContrasenaEnviado(auth_views.PasswordResetDoneView):
    template_name = 'cuentas/recuperar_enviado.html'


class RecuperarContrasenaConfirmar(auth_views.PasswordResetConfirmView):
    template_name = 'cuentas/recuperar_confirmar.html'
    success_url = reverse_lazy('cuentas:password_reset_complete')


class RecuperarContrasenaListo(auth_views.PasswordResetCompleteView):
    template_name = 'cuentas/recuperar_listo.html'
