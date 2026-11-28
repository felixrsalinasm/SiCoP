"""Avisos de nombramientos por vencer y de alumnos cerca del plazo máximo."""
from datetime import date, timedelta

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.cuentas.avisos import avisos_nombramientos, avisos_plazos
from apps.cuentas.models import Usuario
from apps.nombramientos.models import CatTipoNombramiento, Nombramiento
from apps.personas.models import Estudiante, Persona
from apps.programas.models import Programa


def meses_atras(meses):
    hoy = date.today()
    anio, mes = divmod(hoy.month - 1 - meses, 12)
    return date(hoy.year + anio, mes + 1, 1)


class TestAvisos(TestCase):
    def setUp(self):
        self.tipo = CatTipoNombramiento.objects.create(nombramiento='Tipo aviso')
        self.programa = Programa.objects.create(siglas='MAV', nombre='Maestría Avisos', nivel='MAESTRIA')

    def nombramiento(self, dias):
        return Nombramiento.objects.create(tipo=self.tipo, clave=f'C{dias}',
                                           fecha_vencimiento=date.today() + timedelta(days=dias))

    def alumno(self, matricula, meses):
        persona = Persona.objects.create(nombres='Alumno', paterno=matricula, materno='X', email=f'{matricula}@ipn.mx')
        return Estudiante.objects.create(persona=persona, matricula=matricula, programa=self.programa,
                                         generacion=meses_atras(meses).year, fecha_ingreso=meses_atras(meses))

    def test_nombramientos_por_vencer_y_vencidos(self):
        proximo, vencido, lejano = self.nombramiento(10), self.nombramiento(-5), self.nombramiento(200)
        avisos = {a.url_pk: a for a in avisos_nombramientos()}
        self.assertEqual(avisos[proximo.pk].nivel, 'aviso')
        self.assertEqual(avisos[vencido.pk].nivel, 'peligro')
        self.assertNotIn(lejano.pk, avisos)

    def test_alumnos_cerca_y_fuera_del_plazo(self):
        # Maestría de tiempo completo: plazo de 30 meses.
        cerca, fuera, a_tiempo = self.alumno('A1', 26), self.alumno('A2', 33), self.alumno('A3', 6)
        avisos = {a.url_pk: a for a in avisos_plazos()}
        self.assertEqual(avisos[cerca.pk].nivel, 'aviso')
        self.assertEqual(avisos[fuera.pk].nivel, 'peligro')
        self.assertNotIn(a_tiempo.pk, avisos)

    def test_pagina_y_panel_de_avisos(self):
        self.nombramiento(3)
        usuario = Usuario.objects.create_user('sec', password='Clave.Segura.1', rol=Usuario.Roles.SECRETARIA)
        usuario.groups.add(Group.objects.get(name='Secretaria'))
        self.client.login(username='sec', password='Clave.Segura.1')
        self.assertContains(self.client.get(reverse('cuentas:avisos')), 'Vence en 3 días')
        self.assertContains(self.client.get(reverse('cuentas:dashboard')), '1 nombramiento por vencer')

    def test_profesor_no_ve_avisos(self):
        usuario = Usuario.objects.create_user('prof', password='Clave.Segura.1', rol=Usuario.Roles.PROFESOR)
        usuario.groups.add(Group.objects.get(name='Profesor'))
        self.client.login(username='prof', password='Clave.Segura.1')
        self.assertEqual(self.client.get(reverse('cuentas:avisos')).status_code, 403)
