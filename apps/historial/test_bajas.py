"""Bajas lógicas, eliminaciones seguras y bitácora."""
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from apps.cuentas.test_paginas import cargar_datos_prueba
from apps.historial.models import Registro
from apps.historial.utils import obtener_ip
from apps.nombramientos.models import CatTipoNombramiento
from apps.personas.models import Estudiante, Persona, Profesor
from apps.programas.models import Coordinador, Laboratorio, Programa
from apps.tesis.models import ComiteTutorial, DirectorTesis, Tesis


class TestBajaLogica(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar_datos_prueba()

    def setUp(self):
        self.client.login(username='administrador1', password='Adm1n1234!')

    def test_baja_de_profesor_no_borra_el_registro(self):
        profesor = Profesor.objects.filter(activo=True).first()
        self.client.post(reverse('personas:eliminar_profesor', args=[profesor.pk]))
        profesor.refresh_from_db()
        self.assertFalse(profesor.activo)
        self.assertTrue(Registro.objects.filter(accion='BAJA', modulo='Profesor').exists())

    def test_baja_definitiva_de_alumno_conserva_su_tesis(self):
        alumno = Estudiante.objects.filter(estado='ACTIVO', tesis__isnull=False).first()
        tesis = alumno.tesis.count()
        self.client.post(reverse('personas:eliminar_estudiante', args=[alumno.pk]))
        alumno.refresh_from_db()
        self.assertEqual(alumno.estado, Estudiante.Estado.BAJA_DEFINITIVA)
        self.assertEqual(alumno.tesis.count(), tesis)

    def test_baja_de_programa_con_alumnos_no_falla(self):
        programa = Programa.objects.filter(estudiantes__isnull=False).first()
        respuesta = self.client.post(reverse('programas:eliminar_programa', args=[programa.pk]))
        self.assertEqual(respuesta.status_code, 302)
        programa.refresh_from_db()
        self.assertFalse(programa.activo)

    def test_baja_de_director_registra_fecha_de_termino(self):
        director = DirectorTesis.objects.filter(activo=True).first()
        self.client.post(reverse('tesis:eliminar_director', args=[director.pk]))
        director.refresh_from_db()
        self.assertFalse(director.activo)
        self.assertIsNotNone(director.fecha_termino)

    def test_baja_de_miembro_del_comite(self):
        miembro = ComiteTutorial.objects.filter(activo=True).first()
        self.client.post(reverse('tesis:eliminar_comite', args=[miembro.pk]))
        miembro.refresh_from_db()
        self.assertFalse(miembro.activo)
        self.assertIsNotNone(miembro.fecha_termino)

    def test_concluir_periodo_de_coordinador(self):
        coordinador = Coordinador.objects.filter(fecha_fin__isnull=True).first()
        self.client.post(reverse('programas:eliminar_coordinador', args=[coordinador.pk]))
        coordinador.refresh_from_db()
        self.assertIsNotNone(coordinador.fecha_fin)

    def test_baja_repetida_no_se_registra_dos_veces(self):
        profesor = Profesor.objects.filter(activo=True).first()
        url = reverse('personas:eliminar_profesor', args=[profesor.pk])
        self.client.post(url)
        self.client.post(url)
        self.assertEqual(Registro.objects.filter(accion='BAJA', modulo='Profesor').count(), 1)

    def test_secretaria_no_puede_dar_de_baja(self):
        self.client.logout()
        self.client.login(username='secretaria1', password='Secr1234!')
        profesor = Profesor.objects.filter(activo=True).first()
        respuesta = self.client.post(reverse('personas:eliminar_profesor', args=[profesor.pk]))
        self.assertEqual(respuesta.status_code, 403)
        profesor.refresh_from_db()
        self.assertTrue(profesor.activo)


class TestEliminacionSegura(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar_datos_prueba()

    def setUp(self):
        self.client.login(username='administrador1', password='Adm1n1234!')

    def test_no_se_elimina_persona_que_es_profesor(self):
        persona = Profesor.objects.first().persona
        self.client.post(reverse('personas:eliminar_persona', args=[persona.pk]))
        self.assertTrue(Persona.objects.filter(pk=persona.pk).exists())

    def test_eliminar_persona_guarda_copia_de_sus_datos(self):
        persona = Persona.objects.create(nombres='Temporal', paterno='Prueba', materno='Borrado',
                                         email='temporal@ipn.mx')
        self.client.post(reverse('personas:eliminar_persona', args=[persona.pk]))
        self.assertFalse(Persona.objects.filter(pk=persona.pk).exists())
        registro = Registro.objects.get(accion='ELIMINAR', modulo='Persona')
        self.assertEqual(registro.datos['campos']['email'], 'temporal@ipn.mx')

    def test_tipo_de_nombramiento_en_uso_no_provoca_error(self):
        tipo = CatTipoNombramiento.objects.filter(nombramientos__isnull=False).first()
        respuesta = self.client.post(reverse('nombramientos:eliminar_tipo', args=[tipo.pk]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(CatTipoNombramiento.objects.filter(pk=tipo.pk).exists())

    def test_no_se_elimina_tesis_con_directores(self):
        tesis = Tesis.objects.filter(directores__isnull=False).first()
        self.client.post(reverse('tesis:eliminar_tesis', args=[tesis.pk]))
        self.assertTrue(Tesis.objects.filter(pk=tesis.pk).exists())

    def test_no_se_elimina_laboratorio_con_profesores(self):
        laboratorio = Laboratorio.objects.filter(profesores__isnull=False).first()
        self.client.post(reverse('programas:eliminar_laboratorio', args=[laboratorio.pk]))
        self.assertTrue(Laboratorio.objects.filter(pk=laboratorio.pk).exists())


class TestIpDeBitacora(TestCase):
    def setUp(self):
        self.fabrica = RequestFactory()

    @override_settings(CONFIAR_PROXY=False)
    def test_ignora_x_forwarded_for_por_defecto(self):
        solicitud = self.fabrica.get('/', HTTP_X_FORWARDED_FOR='1.2.3.4', REMOTE_ADDR='10.0.0.5')
        self.assertEqual(obtener_ip(solicitud), '10.0.0.5')

    @override_settings(CONFIAR_PROXY=True)
    def test_usa_x_forwarded_for_si_hay_proxy_de_confianza(self):
        solicitud = self.fabrica.get('/', HTTP_X_FORWARDED_FOR='1.2.3.4, 10.0.0.1', REMOTE_ADDR='10.0.0.5')
        self.assertEqual(obtener_ip(solicitud), '1.2.3.4')
