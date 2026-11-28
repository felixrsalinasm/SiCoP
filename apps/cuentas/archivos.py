"""Validación de los archivos que se suben al sistema.

Se revisan extensión, tamaño y contenido real del archivo; la extensión sola no
basta, porque cualquier archivo puede renombrarse como .pdf.
"""
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

MAX_PDF_MB = 5
MAX_IMAGEN_MB = 2


def _es_nuevo(archivo):
    # Al editar sin cambiar el archivo, el formulario devuelve el que ya estaba guardado.
    return isinstance(archivo, UploadedFile)


def _validar_tamano(archivo, maximo_mb):
    if archivo.size > maximo_mb * 1024 * 1024:
        raise ValidationError(f'El archivo pesa más de {maximo_mb} MB.')


def validar_pdf(archivo):
    if not archivo or not _es_nuevo(archivo):
        return archivo
    if not archivo.name.lower().endswith('.pdf'):
        raise ValidationError('Solo se permiten archivos PDF.')
    _validar_tamano(archivo, MAX_PDF_MB)
    inicio = archivo.read(5)
    archivo.seek(0)
    if inicio != b'%PDF-':
        raise ValidationError('El archivo no es un PDF válido.')
    return archivo


def validar_imagen(archivo):
    if not archivo or not _es_nuevo(archivo):
        return archivo
    if not archivo.name.lower().endswith(('.jpg', '.jpeg', '.png')):
        raise ValidationError('Solo se permiten imágenes JPG o PNG.')
    _validar_tamano(archivo, MAX_IMAGEN_MB)
    # El contenido de la imagen ya lo verifica forms.ImageField con Pillow.
    return archivo
