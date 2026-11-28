"""Cada rol ve solo la información que le corresponde."""
from django.db.models import Q
from django.test import TestCase
from django.urls import reverse

from apps.cuentas.test_paginas import cargar_datos_prueba
from apps.personas.models import Estudiante, Profesor
from apps.programas.models import Programa
from apps.tesis.models import DirectorTesis, JuradoExamen, Tesis


class TestPrivacidadProfesor(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar_datos_prueba()

    def setUp(self):
        # profesor2 participa en 3 de las 4 tesis de los datos de prueba.
        self.client.login(username='profesor2', password='Prof1234!')
        self.profesor = Profesor.objects.get(persona__usuario__username='profesor2')
        self.propias = Tesis.objects.filter(
            Q(directores__profesor=self.profesor) | Q(comite_tutorial__profesor=self.profesor)
            | Q(alumno__jurados__profesor=self.profesor)
        ).distinct()

    def test_solo_lista_las_tesis_en_las_que_participa(self):
        respuesta = self.client.get(reverse('tesis:lista_tesis'))
        mostradas = set(t.pk for t in respuesta.context['tesis_lista'])
        self.assertEqual(mostradas, set(self.propias.values_list('pk', flat=True)))
        self.assertLess(len(mostradas), Tesis.objects.count())

    def test_no_abre_una_tesis_ajena(self):
        ajena = Tesis.objects.exclude(pk__in=self.propias).first()
        self.assertEqual(self.client.get(reverse('tesis:detalle_tesis', args=[ajena.pk])).status_code, 404)

    def test_comites_y_directores_solo_de_sus_tesis(self):
        comites = self.client.get(reverse('tesis:lista_comite')).context['comites']
        directores = self.client.get(reverse('tesis:lista_directores')).context['directores']
        for registro in list(comites) + list(directores):
            self.assertIn(registro.tesis_id, set(self.propias.values_list('pk', flat=True)))
        self.assertLess(len(directores), DirectorTesis.objects.count())

    def test_jurados_solo_de_sus_alumnos_o_donde_participa(self):
        jurados = self.client.get(reverse('tesis:lista_jurado')).context['jurados']
        alumnos = set(self.propias.values_list('alumno', flat=True))
        for jurado in jurados:
            self.assertTrue(jurado.estudiante_id in alumnos or jurado.profesor_id == self.profesor.pk)

    def test_solo_ve_su_propia_ficha(self):
        otro = Profesor.objects.exclude(pk=self.profesor.pk).first()
        self.assertEqual(self.client.get(reverse('personas:detalle_profesor', args=[self.profesor.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('personas:detalle_profesor', args=[otro.pk])).status_code, 404)


class TestPrivacidadCoordinador(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar_datos_prueba()

    def setUp(self):
        self.client.login(username='coordinador1', password='Coord1234!')
        self.dcc = Programa.objects.get(siglas='DCC')

    def test_solo_ve_el_programa_que_coordina(self):
        programas = self.client.get(reverse('programas:lista_programas')).context['programas']
        self.assertEqual([p.siglas for p in programas], ['DCC'])
        otro = Programa.objects.exclude(pk=self.dcc.pk).first()
        self.assertEqual(self.client.get(reverse('programas:detalle_programa', args=[otro.pk])).status_code, 404)

    def test_solo_ve_alumnos_y_tesis_de_su_programa(self):
        alumnos = self.client.get(reverse('personas:lista_estudiantes')).context['estudiantes']
        self.assertTrue(alumnos)
        self.assertTrue(all(a.programa_id == self.dcc.pk for a in alumnos))
        tesis = self.client.get(reverse('tesis:lista_tesis')).context['tesis_lista']
        self.assertTrue(all(t.programa_id == self.dcc.pk for t in tesis))
        ajeno = Estudiante.objects.exclude(programa=self.dcc).first()
        self.assertEqual(self.client.get(reverse('personas:detalle_estudiante', args=[ajeno.pk])).status_code, 404)

    def test_exportacion_solo_incluye_su_programa(self):
        respuesta = self.client.get(reverse('personas:exportar_estudiantes_csv'))
        contenido = respuesta.content.decode('utf-8-sig')
        for alumno in Estudiante.objects.exclude(programa=self.dcc):
            self.assertNotIn(alumno.matricula, contenido)
        for alumno in Estudiante.objects.filter(programa=self.dcc):
            self.assertIn(alumno.matricula, contenido)

    def test_avisos_solo_de_su_programa(self):
        plazos = self.client.get(reverse('cuentas:avisos')).context['plazos']
        self.assertTrue(all(' — DCC' in aviso.titulo for aviso in plazos))

    def test_no_ve_el_listado_general_de_personas(self):
        self.assertEqual(self.client.get(reverse('personas:lista_personas')).status_code, 403)

    def test_jurados_y_directores_de_su_programa(self):
        jurados = self.client.get(reverse('tesis:lista_jurado')).context['jurados']
        self.assertTrue(all(j.estudiante.programa_id == self.dcc.pk for j in jurados))
        directores = self.client.get(reverse('tesis:lista_directores')).context['directores']
        self.assertTrue(all(d.tesis.programa_id == self.dcc.pk for d in directores))
        self.assertLess(len(directores), DirectorTesis.objects.count())

    def test_coordinador_sin_programa_no_ve_alumnos(self):
        from apps.programas.models import Coordinador
        Coordinador.objects.filter(profesor__persona__usuario__username='coordinador1').update(fecha_fin='2025-12-31')
        alumnos = self.client.get(reverse('personas:lista_estudiantes')).context['estudiantes']
        self.assertEqual(len(alumnos), 0)
        self.assertContains(self.client.get(reverse('cuentas:dashboard')), 'No tienes un programa asignado')

    def test_administrador_sigue_viendo_todo(self):
        self.client.logout()
        self.client.login(username='administrador1', password='Adm1n1234!')
        tesis = self.client.get(reverse('tesis:lista_tesis')).context['tesis_lista']
        self.assertEqual(len(tesis), Tesis.objects.count())
        self.assertEqual(len(self.client.get(reverse('tesis:lista_jurado')).context['jurados']),
                         min(JuradoExamen.objects.count(), 20))
