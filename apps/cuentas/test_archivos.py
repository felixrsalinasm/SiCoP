"""Validación de archivos subidos (PDF de nombramientos y fotos de personas)."""
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from apps.cuentas.archivos import MAX_IMAGEN_MB, MAX_PDF_MB, validar_imagen, validar_pdf

PDF_MINIMO = b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF'


class TestValidarPdf(SimpleTestCase):
    def test_acepta_pdf_valido(self):
        archivo = SimpleUploadedFile('oficio.pdf', PDF_MINIMO, content_type='application/pdf')
        self.assertIs(validar_pdf(archivo), archivo)

    def test_rechaza_otra_extension(self):
        archivo = SimpleUploadedFile('virus.exe', PDF_MINIMO)
        with self.assertRaises(ValidationError):
            validar_pdf(archivo)

    def test_rechaza_archivo_renombrado_como_pdf(self):
        archivo = SimpleUploadedFile('falso.pdf', b'MZ\x90\x00 esto no es un pdf')
        with self.assertRaises(ValidationError):
            validar_pdf(archivo)

    def test_rechaza_pdf_demasiado_grande(self):
        contenido = PDF_MINIMO + b'0' * (MAX_PDF_MB * 1024 * 1024)
        archivo = SimpleUploadedFile('grande.pdf', contenido)
        with self.assertRaises(ValidationError):
            validar_pdf(archivo)

    def test_sin_archivo_no_falla(self):
        self.assertIsNone(validar_pdf(None))


class TestValidarImagen(SimpleTestCase):
    def test_rechaza_extension_no_permitida(self):
        archivo = SimpleUploadedFile('foto.gif', b'GIF89a')
        with self.assertRaises(ValidationError):
            validar_imagen(archivo)

    def test_rechaza_imagen_demasiado_grande(self):
        archivo = SimpleUploadedFile('foto.png', b'0' * (MAX_IMAGEN_MB * 1024 * 1024 + 1))
        with self.assertRaises(ValidationError):
            validar_imagen(archivo)
