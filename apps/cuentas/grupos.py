"""Grupos de permisos de SiCoP y su relación con el rol de cada usuario.

Los grupos se crean automáticamente después de cada `migrate` (ver apps.py), de modo
que una instalación nueva queda lista sin cargar los datos de prueba.
"""
from django.apps import apps as registro_apps
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

# Rol del usuario -> nombre del grupo que controla su acceso.
GRUPO_POR_ROL = {
    'ADMIN': 'Administrador',
    'COORDINADOR': 'Coordinador',
    'SECRETARIA': 'Secretaria',
    'PROFESOR': 'Profesor',
}

# Grupo -> (modelos, acciones) como 'app_label.Modelo'.
PERMISOS = {
    'Administrador': ([
        'personas.Persona', 'personas.Profesor', 'personas.Estudiante',
        'programas.Programa', 'programas.Laboratorio', 'programas.Coordinador',
        'nombramientos.CatTipoNombramiento', 'nombramientos.Nombramiento',
        'tesis.Tesis', 'tesis.DirectorTesis', 'tesis.ComiteTutorial', 'tesis.JuradoExamen',
        'historial.Registro', 'cuentas.Usuario',
    ], ['add', 'change', 'delete', 'view']),
    'Secretaria': ([
        'personas.Persona', 'personas.Profesor', 'personas.Estudiante',
        'tesis.Tesis', 'nombramientos.Nombramiento',
    ], ['add', 'change', 'view']),
    'Profesor': (['tesis.Tesis', 'tesis.ComiteTutorial', 'personas.Profesor'], ['view']),
    'Coordinador': ([
        'personas.Persona', 'personas.Profesor', 'personas.Estudiante',
        'programas.Programa', 'programas.Laboratorio', 'programas.Coordinador',
        'nombramientos.Nombramiento', 'tesis.Tesis', 'tesis.DirectorTesis',
        'tesis.ComiteTutorial', 'tesis.JuradoExamen',
    ], ['view']),
}


def configurar_grupos():
    """Crea los grupos y les asigna sus permisos. Se puede ejecutar varias veces."""
    for nombre, (modelos, acciones) in PERMISOS.items():
        grupo, _ = Group.objects.get_or_create(name=nombre)
        permisos = []
        for etiqueta in modelos:
            try:
                modelo = registro_apps.get_model(etiqueta)
            except LookupError:
                continue
            tipo = ContentType.objects.get_for_model(modelo)
            codigos = [f'{accion}_{tipo.model}' for accion in acciones]
            permisos += Permission.objects.filter(content_type=tipo, codename__in=codigos)
        grupo.permissions.set(permisos)


def asignar_grupo_por_rol(usuario):
    """Deja al usuario únicamente en el grupo que corresponde a su rol."""
    nombre = GRUPO_POR_ROL.get(usuario.rol)
    grupos = Group.objects.filter(name__in=GRUPO_POR_ROL.values())
    usuario.groups.remove(*grupos)
    if nombre:
        grupo, _ = Group.objects.get_or_create(name=nombre)
        usuario.groups.add(grupo)


def _al_migrar(sender, **kwargs):
    configurar_grupos()
