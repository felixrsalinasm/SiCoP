"""Gestión de usuarios desde la plataforma y creación automática de grupos."""
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.cuentas.grupos import GRUPO_POR_ROL
from apps.cuentas.models import Usuario
from apps.historial.models import Registro
from apps.personas.models import Persona

CONTRASENA = 'UnaClaveSegura.2026'


class TestGruposAutomaticos(TestCase):
    def test_los_grupos_existen_sin_cargar_datos_de_prueba(self):
        # Se crean al migrar la base de pruebas, igual que en una instalación nueva.
        for nombre in GRUPO_POR_ROL.values():
            self.assertTrue(Group.objects.filter(name=nombre).exists(), nombre)

    def test_administrador_tiene_permisos(self):
        self.assertTrue(Group.objects.get(name='Administrador').permissions.exists())


class TestGestionUsuarios(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_user('jefa', password=CONTRASENA, rol=Usuario.Roles.ADMIN)
        self.admin.groups.add(Group.objects.get(name='Administrador'))
        self.secretaria = Usuario.objects.create_user('sec', password=CONTRASENA, rol=Usuario.Roles.SECRETARIA)
        self.secretaria.groups.add(Group.objects.get(name='Secretaria'))
        self.client.login(username='jefa', password=CONTRASENA)

    def datos(self, **extra):
        base = {'username': 'nuevo', 'first_name': 'Ana', 'last_name': 'Pérez', 'email': 'ana@ipn.mx',
                'rol': 'SECRETARIA', 'password1': CONTRASENA, 'password2': CONTRASENA}
        base.update(extra)
        return base

    def test_crear_usuario_asigna_el_grupo_de_su_rol(self):
        respuesta = self.client.post(reverse('cuentas:crear_usuario'), self.datos())
        self.assertRedirects(respuesta, reverse('cuentas:lista_usuarios'))
        nuevo = Usuario.objects.get(username='nuevo')
        self.assertEqual(list(nuevo.groups.values_list('name', flat=True)), ['Secretaria'])
        self.assertTrue(Registro.objects.filter(modulo='Usuario', accion='CREAR').exists())
        self.assertTrue(self.client.login(username='nuevo', password=CONTRASENA))

    def test_profesor_debe_vincularse_a_una_persona(self):
        respuesta = self.client.post(reverse('cuentas:crear_usuario'), self.datos(rol='PROFESOR'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Usuario.objects.filter(username='nuevo').exists())

    def test_profesor_queda_vinculado_a_su_persona(self):
        persona = Persona.objects.create(nombres='Luis', paterno='Ramos', materno='Gil', email='luis@ipn.mx')
        self.client.post(reverse('cuentas:crear_usuario'), self.datos(rol='PROFESOR', persona=persona.pk))
        persona.refresh_from_db()
        self.assertEqual(persona.usuario.username, 'nuevo')

    def test_contrasena_debil_es_rechazada(self):
        respuesta = self.client.post(reverse('cuentas:crear_usuario'),
                                     self.datos(password1='12345678', password2='12345678'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Usuario.objects.filter(username='nuevo').exists())

    def test_cambiar_rol_cambia_el_grupo(self):
        self.client.post(reverse('cuentas:editar_usuario', args=[self.secretaria.pk]), {
            'first_name': '', 'last_name': '', 'email': 'sec@ipn.mx', 'rol': 'ADMIN',
        })
        self.assertEqual(list(self.secretaria.groups.values_list('name', flat=True)), ['Administrador'])

    def test_no_puede_quitarse_su_propio_rol(self):
        self.client.post(reverse('cuentas:editar_usuario', args=[self.admin.pk]), {
            'first_name': '', 'last_name': '', 'email': 'jefa@ipn.mx', 'rol': 'SECRETARIA',
        })
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.rol, Usuario.Roles.ADMIN)

    def test_desactivar_impide_iniciar_sesion(self):
        self.client.post(reverse('cuentas:desactivar_usuario', args=[self.secretaria.pk]))
        self.secretaria.refresh_from_db()
        self.assertFalse(self.secretaria.is_active)
        self.client.logout()
        self.assertFalse(self.client.login(username='sec', password=CONTRASENA))

    def test_no_puede_desactivarse_a_si_mismo(self):
        self.client.post(reverse('cuentas:desactivar_usuario', args=[self.admin.pk]))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_reactivar_usuario(self):
        self.secretaria.is_active = False
        self.secretaria.save()
        self.client.post(reverse('cuentas:reactivar_usuario', args=[self.secretaria.pk]))
        self.secretaria.refresh_from_db()
        self.assertTrue(self.secretaria.is_active)

    def test_restablecer_contrasena(self):
        nueva = 'OtraClaveSegura.2027'
        self.client.post(reverse('cuentas:contrasena_usuario', args=[self.secretaria.pk]),
                         {'new_password1': nueva, 'new_password2': nueva})
        self.client.logout()
        self.assertTrue(self.client.login(username='sec', password=nueva))

    def test_secretaria_no_administra_usuarios(self):
        self.client.logout()
        self.client.login(username='sec', password=CONTRASENA)
        for nombre in ('cuentas:lista_usuarios', 'cuentas:crear_usuario'):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)


class TestSuperusuario(TestCase):
    def test_superusuario_tiene_rol_de_administrador(self):
        usuario = Usuario.objects.create_superuser('root', 'root@ipn.mx', CONTRASENA)
        self.assertEqual(usuario.rol, Usuario.Roles.ADMIN)
        self.client.login(username='root', password=CONTRASENA)
        self.assertEqual(self.client.get(reverse('cuentas:lista_usuarios')).status_code, 200)
