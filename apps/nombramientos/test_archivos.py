"""Los oficios adjuntos solo se entregan a usuarios con permiso."""
import shutil
import tempfile

from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.cuentas.models import Usuario
from apps.nombramientos.models import CatTipoNombramiento, Nombramiento

CARPETA = tempfile.mkdtemp()
PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'


@override_settings(MEDIA_ROOT=CARPETA)
class TestDescargaProtegida(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA, ignore_errors=True)

    def setUp(self):
        tipo = CatTipoNombramiento.objects.create(nombramiento='Tipo de prueba')
        self.nombramiento = Nombramiento.objects.create(tipo=tipo, clave='PR-1')
        self.nombramiento.archivo.save('oficio.pdf', ContentFile(PDF))
        for usuario, grupo in (('sec', 'Secretaria'), ('prof', 'Profesor')):
            u = Usuario.objects.create_user(usuario, password='Clave.Segura.1')
            u.groups.add(Group.objects.get(name=grupo))
        self.url = reverse('nombramientos:archivo_nombramiento', args=[self.nombramiento.pk])

    def test_secretaria_descarga_el_oficio(self):
        self.client.login(username='sec', password='Clave.Segura.1')
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(b''.join(respuesta.streaming_content), PDF)

    def test_profesor_no_puede_descargarlo(self):
        self.client.login(username='prof', password='Clave.Segura.1')
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_sin_sesion_redirige_al_inicio_de_sesion(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_la_carpeta_media_no_es_publica(self):
        self.client.login(username='sec', password='Clave.Segura.1')
        self.assertEqual(self.client.get('/media/' + self.nombramiento.archivo.name).status_code, 404)
