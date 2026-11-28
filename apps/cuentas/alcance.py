"""Qué información puede ver cada usuario según su rol (privacidad).

- Administrador y Secretaria: toda la información.
- Coordinador: solo los alumnos, tesis y comités de los programas que coordina
  actualmente (registro de Coordinador sin fecha de fin).
- Profesor: solo las tesis en las que participa como director, miembro del comité
  tutorial o sinodal, y su propia ficha.

Las vistas aplican estos filtros a sus consultas; así, un registro fuera del alcance
del usuario no aparece en las listas y su página de detalle responde 404.
"""
from django.db.models import Q

GRUPOS_CON_ACCESO_TOTAL = ('Administrador', 'Secretaria')


def _grupos(usuario):
    if not hasattr(usuario, '_grupos_sicop'):
        usuario._grupos_sicop = set(usuario.groups.values_list('name', flat=True))
    return usuario._grupos_sicop


def acceso_total(usuario):
    return usuario.is_superuser or bool(_grupos(usuario) & set(GRUPOS_CON_ACCESO_TOTAL))


def es_coordinador_limitado(usuario):
    return not acceso_total(usuario) and 'Coordinador' in _grupos(usuario)


def es_profesor_limitado(usuario):
    return (not acceso_total(usuario) and 'Coordinador' not in _grupos(usuario)
            and 'Profesor' in _grupos(usuario))


def profesor_de(usuario):
    persona = getattr(usuario, 'persona', None)
    return getattr(persona, 'profesor', None) if persona else None


def programas_coordinados(usuario):
    from apps.programas.models import Programa
    profesor = profesor_de(usuario)
    if profesor is None:
        return Programa.objects.none()
    return Programa.objects.filter(
        coordinadores__profesor=profesor, coordinadores__fecha_fin__isnull=True
    ).distinct()


def tesis_visibles(usuario, consulta=None):
    from apps.tesis.models import Tesis
    consulta = Tesis.objects.all() if consulta is None else consulta
    if acceso_total(usuario):
        return consulta
    if es_coordinador_limitado(usuario):
        return consulta.filter(programa__in=programas_coordinados(usuario))
    profesor = profesor_de(usuario)
    if profesor is None:
        return consulta.none()
    ids = Tesis.objects.filter(
        Q(directores__profesor=profesor) | Q(comite_tutorial__profesor=profesor)
        | Q(alumno__jurados__profesor=profesor)
    ).values('pk')
    return consulta.filter(pk__in=ids)


def filtrar_por_programa(usuario, consulta, campo='programa'):
    """Para el Coordinador, limita la consulta a sus programas; a los demás no les afecta."""
    if es_coordinador_limitado(usuario):
        return consulta.filter(**{f'{campo}__in': programas_coordinados(usuario)})
    return consulta


def filtrar_por_tesis(usuario, consulta, campo='tesis'):
    """Limita registros ligados a una tesis (directores, comités) a las tesis visibles."""
    if acceso_total(usuario):
        return consulta
    return consulta.filter(**{f'{campo}__in': tesis_visibles(usuario).values('pk')})
