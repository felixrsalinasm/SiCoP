"""Bloqueo por intentos fallidos, contraseña propia, recuperación por correo y rol Coordinador."""
import re

from django.contrib.auth.models import Group
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.cuentas.models import IntentoFallido, Usuario
from apps.programas.models import Programa

CONTRASENA = 'UnaClaveSegura.2026'


def crear_usuario(nombre, rol, grupo, correo=''):
    usuario = Usuario.objects.create_user(nombre, email=correo, password=CONTRASENA, rol=rol)
    usuario.groups.add(Group.objects.get(name=grupo))
    return usuario


@override_settings(LOGIN_MAX_INTENTOS_USUARIO=3, LOGIN_MAX_INTENTOS_IP=6, LOGIN_MINUTOS_BLOQUEO=15)
class TestBloqueoInicioSesion(TestCase):
    def setUp(self):
        crear_usuario('ana', Usuario.Roles.SECRETARIA, 'Secretaria')
        crear_usuario('beto', Usuario.Roles.SECRETARIA, 'Secretaria')
        self.url = reverse('cuentas:login')

    def entrar(self, usuario, contrasena, ip='10.0.0.1'):
        return self.client.post(self.url, {'username': usuario, 'password': contrasena}, REMOTE_ADDR=ip)

    def test_bloquea_tras_varios_intentos_fallidos(self):
        for _ in range(3):
            self.entrar('ana', 'incorrecta')
        respuesta = self.entrar('ana', CONTRASENA)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'Demasiados intentos fallidos')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_el_bloqueo_no_afecta_a_otros_usuarios(self):
        for _ in range(3):
            self.entrar('ana', 'incorrecta')
        self.assertEqual(self.entrar('beto', CONTRASENA).status_code, 302)

    def test_entrar_correctamente_reinicia_el_contador(self):
        self.entrar('ana', 'incorrecta')
        self.entrar('ana', 'incorrecta')
        self.assertEqual(self.entrar('ana', CONTRASENA).status_code, 302)
        self.assertFalse(IntentoFallido.objects.filter(usuario='ana').exists())

    def test_bloquea_una_ip_que_prueba_muchos_usuarios(self):
        for i in range(6):
            self.entrar(f'inventado{i}', 'x', ip='10.0.0.9')
        self.assertContains(self.entrar('beto', CONTRASENA, ip='10.0.0.9'), 'Demasiados intentos fallidos')
        self.assertEqual(self.entrar('beto', CONTRASENA, ip='10.0.0.2').status_code, 302)


class TestContrasenaPropia(TestCase):
    def setUp(self):
        self.usuario = crear_usuario('ana', Usuario.Roles.SECRETARIA, 'Secretaria', 'ana@ipn.mx')

    def test_cambiar_su_propia_contrasena(self):
        self.client.login(username='ana', password=CONTRASENA)
        nueva = 'OtraClaveSegura.2027'
        respuesta = self.client.post(reverse('cuentas:cambiar_contrasena'), {
            'old_password': CONTRASENA, 'new_password1': nueva, 'new_password2': nueva,
        })
        self.assertRedirects(respuesta, reverse('cuentas:dashboard'))
        self.client.logout()
        self.assertTrue(self.client.login(username='ana', password=nueva))

    def test_requiere_la_contrasena_actual(self):
        self.client.login(username='ana', password=CONTRASENA)
        self.client.post(reverse('cuentas:cambiar_contrasena'), {
            'old_password': 'equivocada', 'new_password1': 'OtraClave.2027', 'new_password2': 'OtraClave.2027',
        })
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password(CONTRASENA))

    def test_recuperar_contrasena_por_correo(self):
        self.client.post(reverse('cuentas:password_reset'), {'email': 'ana@ipn.mx'})
        self.assertEqual(len(mail.outbox), 1)
        enlace = re.search(r'https?://[^/]+(/cuentas/recuperar/\S+/)', mail.outbox[0].body).group(1)
        formulario = self.client.get(enlace, follow=True)
        nueva = 'ClaveRecuperada.2028'
        self.client.post(formulario.redirect_chain[-1][0], {'new_password1': nueva, 'new_password2': nueva})
        self.assertTrue(self.client.login(username='ana', password=nueva))

    def test_correo_no_registrado_no_revela_nada(self):
        respuesta = self.client.post(reverse('cuentas:password_reset'), {'email': 'nadie@ipn.mx'})
        self.assertRedirects(respuesta, reverse('cuentas:password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)


class TestRolCoordinador(TestCase):
    def setUp(self):
        crear_usuario('coord', Usuario.Roles.COORDINADOR, 'Coordinador')
        self.programa = Programa.objects.create(siglas='MP', nombre='Maestría P', nivel='MAESTRIA')
        self.client.login(username='coord', password=CONTRASENA)

    def test_consulta_informacion_academica(self):
        for nombre in ('programas:lista_programas', 'personas:lista_estudiantes', 'tesis:lista_tesis',
                       'nombramientos:lista_nombramientos', 'cuentas:avisos'):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)

    def test_no_modifica_informacion(self):
        for url in (reverse('programas:crear_programa'), reverse('programas:editar_programa', args=[self.programa.pk]),
                    reverse('personas:crear_persona'), reverse('tesis:crear_tesis'), reverse('cuentas:lista_usuarios')):
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_menu_muestra_sus_secciones(self):
        respuesta = self.client.get(reverse('cuentas:dashboard'))
        self.assertContains(respuesta, reverse('programas:lista_programas'))
        self.assertContains(respuesta, reverse('cuentas:avisos'))
