from django.contrib.auth.models import AbstractUser
from django.db import models

class Usuario(AbstractUser):
    class Roles(models.TextChoices):
        ADMIN = 'ADMIN', 'Administrador'
        COORDINADOR = 'COORDINADOR', 'Coordinador'
        SECRETARIA = 'SECRETARIA', 'Secretaria'
        PROFESOR = 'PROFESOR', 'Profesor'

    rol = models.CharField(max_length=20, choices=Roles.choices, default=Roles.SECRETARIA)

    class Meta:
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'

    def save(self, *args, **kwargs):
        # Un superusuario (p. ej., creado con `createsuperuser`) siempre es Administrador.
        if self.is_superuser:
            self.rol = self.Roles.ADMIN
        super().save(*args, **kwargs)

    def es_admin(self):
        return self.rol == self.Roles.ADMIN

    def es_coordinador(self):
        return self.rol == self.Roles.COORDINADOR

    def es_secretaria(self):
        return self.rol == self.Roles.SECRETARIA

    def es_profesor(self):
        return self.rol == self.Roles.PROFESOR


class IntentoFallido(models.Model):
    """Inicio de sesión fallido; sirve para frenar intentos repetidos de adivinar contraseñas."""
    usuario = models.CharField(max_length=150, db_index=True)
    ip = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'intento fallido de inicio de sesión'
        verbose_name_plural = 'intentos fallidos de inicio de sesión'
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.usuario} desde {self.ip} ({self.fecha:%Y-%m-%d %H:%M})'
