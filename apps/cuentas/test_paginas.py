"""Recorre todas las páginas del sistema con cada rol usando los datos de prueba.

Complementa las pruebas por módulo: verifica que cada página enlazada se muestre
sin errores, no solo que los permisos sean correctos.
"""
import contextlib
import importlib.util
import io
import re
from pathlib import Path

from django.conf import settings
from django.test import TestCase

RUTA_DATOS = Path(settings.BASE_DIR) / 'scripts' / 'datos_prueba.py'
EXCLUIDAS = ('/static/', '/media/', '/admin/', '/cuentas/logout/')


def cargar_datos_prueba():
    spec = importlib.util.spec_from_file_location('datos_prueba', RUTA_DATOS)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    with contextlib.redirect_stdout(io.StringIO()):
        modulo.crear_datos_prueba()


class TestTodasLasPaginas(TestCase):
    @classmethod
    def setUpTestData(cls):
        cargar_datos_prueba()

    def recorrer(self, usuario, contrasena):
        self.assertTrue(self.client.login(username=usuario, password=contrasena))
        pendientes, visitadas, errores = ['/dashboard/'], set(), []
        while pendientes:
            url = pendientes.pop()
            if url in visitadas:
                continue
            visitadas.add(url)
            respuesta = self.client.get(url)
            if respuesta.status_code >= 400:
                errores.append((url, respuesta.status_code))
                continue
            if respuesta.status_code == 200 and 'text/html' in respuesta.get('Content-Type', ''):
                for enlace in re.findall(r'href="(/[^"#?]*)"', respuesta.content.decode()):
                    if not enlace.startswith(EXCLUIDAS) and enlace not in visitadas:
                        pendientes.append(enlace)
        return visitadas, errores

    def test_administrador_navega_sin_errores(self):
        visitadas, errores = self.recorrer('administrador1', 'Adm1n1234!')
        self.assertEqual(errores, [])
        self.assertGreater(len(visitadas), 100)

    def test_secretaria_navega_sin_errores(self):
        visitadas, errores = self.recorrer('secretaria1', 'Secr1234!')
        self.assertEqual(errores, [])
        self.assertGreater(len(visitadas), 50)

    def test_coordinador_navega_sin_errores(self):
        # Solo consulta: si viera un botón de edición que le respondiera 403, fallaría aquí.
        visitadas, errores = self.recorrer('coordinador1', 'Coord1234!')
        self.assertEqual(errores, [])
        self.assertGreater(len(visitadas), 20)

    def test_profesor_navega_sin_errores(self):
        # El profesor no debe ver enlaces a páginas que le respondan 403.
        visitadas, errores = self.recorrer('profesor1', 'Prof1234!')
        self.assertEqual(errores, [])
        self.assertGreater(len(visitadas), 3)
