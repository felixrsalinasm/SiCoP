from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.personas.models import Persona, Profesor
from apps.programas.models import Coordinador, Laboratorio, Programa


class TestCoordinadorValidaciones(TestCase):
    def setUp(self):
        self.programa = Programa.objects.create(
            siglas='MCC_C', nombre='Maestría Coord', nivel='MAESTRIA', activo=True
        )
        persona1 = Persona.objects.create(
            paterno='Coord', materno='Uno', nombres='Prof', email='coord1@ipn.mx'
        )
        self.prof1 = Profesor.objects.create(
            persona=persona1, grado_academico='DOCTORADO', activo=True
        )
        persona2 = Persona.objects.create(
            paterno='Coord', materno='Dos', nombres='Prof', email='coord2@ipn.mx'
        )
        self.prof2 = Profesor.objects.create(
            persona=persona2, grado_academico='DOCTORADO', activo=True
        )

    def test_segundo_coordinador_activo_rechazado(self):
        Coordinador.objects.create(
            profesor=self.prof1, programa=self.programa,
            fecha_inicio=date(2023, 1, 1)
        )
        coord2 = Coordinador(
            profesor=self.prof2, programa=self.programa,
            fecha_inicio=date(2024, 1, 1)
        )
        with self.assertRaises(ValidationError) as ctx:
            coord2.clean()
        self.assertIn('programa', ctx.exception.message_dict)

    def test_fecha_fin_anterior_a_inicio_rechazada(self):
        coord = Coordinador(
            profesor=self.prof1, programa=self.programa,
            fecha_inicio=date(2024, 1, 1), fecha_fin=date(2023, 6, 1)
        )
        with self.assertRaises(ValidationError) as ctx:
            coord.clean()
        self.assertIn('fecha_fin', ctx.exception.message_dict)


class TestVistasProgramas(TestCase):
    def setUp(self):
        from django.contrib.auth.models import Group
        from apps.cuentas.models import Usuario
        admin = Usuario.objects.create_user(username='adm', password='pass', rol=Usuario.Roles.ADMIN)
        admin.groups.add(Group.objects.get_or_create(name='Administrador')[0])
        secretaria = Usuario.objects.create_user(username='sec', password='pass', rol=Usuario.Roles.SECRETARIA)
        secretaria.groups.add(Group.objects.get_or_create(name='Secretaria')[0])

    def test_admin_crea_programa_con_duracion_por_defecto(self):
        from django.urls import reverse
        self.client.login(username='adm', password='pass')
        respuesta = self.client.post(reverse('programas:crear_programa'), {
            'nombre': 'Maestría de Prueba', 'siglas': 'MPR', 'nivel': 'MAESTRIA', 'activo': 'on',
        })
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Programa.objects.get(siglas='MPR').duracion_maxima_meses, 30)

    def test_duracion_mayor_al_tope_es_rechazada(self):
        programa = Programa(siglas='MX', nombre='Exceso', nivel='MAESTRIA', duracion_maxima_meses=40)
        with self.assertRaises(ValidationError):
            programa.clean()

    def test_url_sin_esquema_se_completa_con_https(self):
        from apps.programas.forms import FormularioPrograma
        formulario = FormularioPrograma(data={
            'nombre': 'Doctorado', 'siglas': 'DPR', 'nivel': 'DOCTORADO', 'url_doc_base': 'ipn.mx/doc',
        })
        self.assertTrue(formulario.is_valid(), formulario.errors)
        self.assertEqual(formulario.cleaned_data['url_doc_base'], 'https://ipn.mx/doc')

    def test_secretaria_no_puede_administrar_programas(self):
        from django.urls import reverse
        self.client.login(username='sec', password='pass')
        self.assertEqual(self.client.get(reverse('programas:lista_programas')).status_code, 403)
        self.assertEqual(self.client.get(reverse('programas:crear_programa')).status_code, 403)

    def test_ficha_de_laboratorio_se_muestra(self):
        from django.urls import reverse
        laboratorio = Laboratorio.objects.create(nombre='Laboratorio de Prueba', siglas='LPR')
        self.client.login(username='adm', password='pass')
        respuesta = self.client.get(reverse('programas:detalle_laboratorio', args=[laboratorio.pk]))
        self.assertContains(respuesta, 'Laboratorio de Prueba')
