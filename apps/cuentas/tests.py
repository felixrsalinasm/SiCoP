from django.contrib.auth.models import Group
from django.test import TestCase, Client
from django.urls import reverse

from apps.cuentas.models import Usuario


class TestCuentas(TestCase):
    def setUp(self):
        self.cliente = Client()
        self.usuario_profesor = Usuario.objects.create_user(
            username='testprof',
            password='Password123!',
            rol=Usuario.Roles.PROFESOR
        )
        grupo_prof, _ = Group.objects.get_or_create(name='Profesor')
        self.usuario_profesor.groups.add(grupo_prof)

        self.usuario_admin = Usuario.objects.create_user(
            username='testadmin',
            password='Password123!',
            rol=Usuario.Roles.ADMIN
        )
        grupo_admin, _ = Group.objects.get_or_create(name='Administrador')
        self.usuario_admin.groups.add(grupo_admin)

    def test_acceso_no_autenticado_redirige_login(self):
        respuesta = self.cliente.get(reverse('cuentas:dashboard'))
        self.assertRedirects(respuesta, f"/cuentas/login/?next={reverse('cuentas:dashboard')}")

    def test_login_invalido_muestra_error(self):
        respuesta = self.cliente.post(reverse('cuentas:login'), {
            'username': 'testprof',
            'password': 'WrongPassword!'
        })
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue('form' in respuesta.context)
        self.assertTrue(respuesta.context['form'].errors)

    def test_login_correcto_admin_redirige_dashboard(self):
        respuesta = self.cliente.post(reverse('cuentas:login'), {
            'username': 'testadmin',
            'password': 'Password123!'
        })
        self.assertRedirects(respuesta, '/dashboard/', fetch_redirect_response=False)

    def test_logout_cierra_la_sesion(self):
        self.cliente.login(username='testadmin', password='Password123!')
        self.cliente.post(reverse('cuentas:logout'))
        respuesta = self.cliente.get(reverse('cuentas:dashboard'))
        self.assertEqual(respuesta.status_code, 302)

    def test_logout_no_acepta_get(self):
        # Cerrar sesión por GET permitiría hacerlo desde un enlace externo.
        self.cliente.login(username='testadmin', password='Password123!')
        self.cliente.get(reverse('cuentas:logout'))
        self.assertEqual(self.cliente.get(reverse('cuentas:dashboard')).status_code, 200)

    def test_profesor_no_ve_historial(self):
        self.cliente.login(username='testprof', password='Password123!')
        self.assertEqual(self.cliente.get(reverse('historial:historial_lista')).status_code, 403)

    def test_panel_muestra_el_rol_del_usuario(self):
        self.cliente.login(username='testadmin', password='Password123!')
        respuesta = self.cliente.get(reverse('cuentas:dashboard'))
        self.assertContains(respuesta, 'Rol actual')
