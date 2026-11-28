from django.urls import path

from .views import (
    CambiarContrasena, RecuperarContrasena, RecuperarContrasenaConfirmar,
    RecuperarContrasenaEnviado, RecuperarContrasenaListo,
    CrearUsuario, DesactivarUsuario, EditarUsuario, ListaUsuarios, ReactivarUsuario,
    RestablecerContrasena, VistaAvisos, VistaDashboard, VistaLogin, VistaLogout,
)

app_name = 'cuentas'

urlpatterns = [
    path('cuentas/login/', VistaLogin.as_view(), name='login'),
    path('cuentas/logout/', VistaLogout.as_view(), name='logout'),
    path('cuentas/contrasena/', CambiarContrasena.as_view(), name='cambiar_contrasena'),
    path('cuentas/recuperar/', RecuperarContrasena.as_view(), name='password_reset'),
    path('cuentas/recuperar/enviado/', RecuperarContrasenaEnviado.as_view(), name='password_reset_done'),
    path('cuentas/recuperar/<uidb64>/<token>/', RecuperarContrasenaConfirmar.as_view(), name='password_reset_confirm'),
    path('cuentas/recuperar/listo/', RecuperarContrasenaListo.as_view(), name='password_reset_complete'),
    path('dashboard/', VistaDashboard.as_view(), name='dashboard'),
    path('avisos/', VistaAvisos.as_view(), name='avisos'),
    path('usuarios/', ListaUsuarios.as_view(), name='lista_usuarios'),
    path('usuarios/nuevo/', CrearUsuario.as_view(), name='crear_usuario'),
    path('usuarios/<int:pk>/editar/', EditarUsuario.as_view(), name='editar_usuario'),
    path('usuarios/<int:pk>/contrasena/', RestablecerContrasena.as_view(), name='contrasena_usuario'),
    path('usuarios/<int:pk>/desactivar/', DesactivarUsuario.as_view(), name='desactivar_usuario'),
    path('usuarios/<int:pk>/reactivar/', ReactivarUsuario.as_view(), name='reactivar_usuario'),
]
