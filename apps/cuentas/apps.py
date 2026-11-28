from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CuentasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cuentas'

    def ready(self):
        from .grupos import _al_migrar
        # Se ejecuta tras migrar cada app; así los permisos de todas ya existen al final.
        post_migrate.connect(_al_migrar, dispatch_uid='sicop_configurar_grupos')
