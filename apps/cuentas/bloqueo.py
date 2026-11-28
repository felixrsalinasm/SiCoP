"""Bloqueo temporal tras varios inicios de sesión fallidos.

Se cuentan los intentos por nombre de usuario y, con un límite más alto, por IP:
así un atacante no puede probar contraseñas sin fin, pero una oficina que comparte
la misma IP no queda bloqueada por los errores de una sola persona.
"""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.historial.utils import obtener_ip

from .models import IntentoFallido


def _limites():
    return (
        getattr(settings, 'LOGIN_MAX_INTENTOS_USUARIO', 5),
        getattr(settings, 'LOGIN_MAX_INTENTOS_IP', 20),
        timedelta(minutes=getattr(settings, 'LOGIN_MINUTOS_BLOQUEO', 15)),
    )


def _normalizar(usuario):
    return (usuario or '').strip().lower()[:150]


def esta_bloqueado(request, usuario):
    max_usuario, max_ip, ventana = _limites()
    desde = timezone.now() - ventana
    recientes = IntentoFallido.objects.filter(fecha__gte=desde)
    if recientes.filter(usuario=_normalizar(usuario)).count() >= max_usuario:
        return True
    ip = obtener_ip(request)
    return bool(ip) and recientes.filter(ip=ip).count() >= max_ip


def registrar_fallo(request, usuario):
    IntentoFallido.objects.create(usuario=_normalizar(usuario), ip=obtener_ip(request))
    # Limpieza: no se conservan intentos de más de un día.
    IntentoFallido.objects.filter(fecha__lt=timezone.now() - timedelta(days=1)).delete()


def limpiar_fallos(usuario):
    IntentoFallido.objects.filter(usuario=_normalizar(usuario)).delete()
