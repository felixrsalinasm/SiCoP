"""La bitácora registra qué cambió en cada edición."""
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.cuentas.models import Usuario
from apps.historial.models import Registro
from apps.programas.models import Programa


class TestCambiosEnBitacora(TestCase):
    def setUp(self):
        admin = Usuario.objects.create_user('adm', password='Clave.Segura.1', rol=Usuario.Roles.ADMIN)
        admin.groups.add(Group.objects.get(name='Administrador'))
        self.client.login(username='adm', password='Clave.Segura.1')
        self.programa = Programa.objects.create(siglas='MCB', nombre='Maestría Bitácora', nivel='MAESTRIA')

    def test_edicion_guarda_valor_anterior_y_nuevo(self):
        self.client.post(reverse('programas:editar_programa', args=[self.programa.pk]), {
            'nombre': 'Maestría Renombrada', 'siglas': 'MCB', 'nivel': 'DOCTORADO',
            'duracion_maxima_meses': 48, 'activo': 'on',
        })
        registro = Registro.objects.get(accion='EDITAR', modulo='Programa')
        cambios = {c['campo']: c for c in registro.datos['cambios']}
        self.assertEqual(cambios['Nombre']['antes'], 'Maestría Bitácora')
        self.assertEqual(cambios['Nombre']['despues'], 'Maestría Renombrada')
        self.assertEqual(cambios['Nivel']['antes'], 'Maestría')
        self.assertEqual(cambios['Nivel']['despues'], 'Doctorado')
        self.assertNotIn('Siglas', cambios)

    def test_la_contrasena_nunca_se_registra(self):
        nueva = 'OtraClaveSegura.2027'
        self.client.post(reverse('cuentas:cambiar_contrasena'), {
            'old_password': 'Clave.Segura.1', 'new_password1': nueva, 'new_password2': nueva,
        })
        for registro in Registro.objects.all():
            self.assertNotIn(nueva, str(registro.datos) + registro.descripcion)
