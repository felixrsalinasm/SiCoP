"""Avisos para la coordinación: vencimientos y plazos que requieren atención."""
from dataclasses import dataclass
from datetime import date, timedelta

from apps.nombramientos.models import Nombramiento
from apps.personas.models import Estudiante

DIAS_ANTICIPACION_NOMBRAMIENTO = 60
DIAS_NOMBRAMIENTO_VENCIDO = 90
MESES_ANTICIPACION_PLAZO = 6


@dataclass
class Aviso:
    nivel: str          # 'peligro' o 'aviso'
    titulo: str
    detalle: str
    url_nombre: str
    url_pk: int


def avisos_nombramientos(hoy=None):
    hoy = hoy or date.today()
    consulta = Nombramiento.objects.select_related('profesor__persona', 'tipo').filter(
        fecha_vencimiento__isnull=False,
        fecha_vencimiento__gte=hoy - timedelta(days=DIAS_NOMBRAMIENTO_VENCIDO),
        fecha_vencimiento__lte=hoy + timedelta(days=DIAS_ANTICIPACION_NOMBRAMIENTO),
    ).order_by('fecha_vencimiento')
    avisos = []
    for nombramiento in consulta:
        dias = (nombramiento.fecha_vencimiento - hoy).days
        titular = nombramiento.profesor.persona.nombre_completo if nombramiento.profesor else 'Sin profesor'
        if dias < 0:
            nivel, detalle = 'peligro', f'Venció hace {-dias} día{"s" if dias != -1 else ""}'
        elif dias == 0:
            nivel, detalle = 'peligro', 'Vence hoy'
        else:
            nivel, detalle = 'aviso', f'Vence en {dias} día{"s" if dias != 1 else ""}'
        avisos.append(Aviso(
            nivel, f'{nombramiento.tipo} — {titular}',
            f'{detalle} ({nombramiento.fecha_vencimiento:%d/%m/%Y}).',
            'nombramientos:detalle_nombramiento', nombramiento.pk,
        ))
    return avisos


def avisos_plazos(hoy=None, usuario=None):
    hoy = hoy or date.today()
    avisos = []
    activos = Estudiante.objects.select_related('persona', 'programa').filter(estado='ACTIVO')
    if usuario is not None:
        from .alcance import filtrar_por_programa
        activos = filtrar_por_programa(usuario, activos)
    for alumno in activos:
        plazo = alumno.plazo_maximo_meses()
        transcurridos = alumno.meses_transcurridos(hoy)
        if not plazo or transcurridos is None:
            continue
        restantes = plazo - transcurridos
        if restantes > MESES_ANTICIPACION_PLAZO:
            continue
        if restantes < 0:
            exceso = -restantes
            nivel, detalle = 'peligro', f'Superó el plazo máximo de {plazo} meses por {exceso} {"mes" if exceso == 1 else "meses"}.'
        else:
            if restantes == 0:
                nivel, detalle = 'aviso', f'Cumple este mes el plazo máximo de {plazo} meses.'
            else:
                nivel, detalle = 'aviso', f'Le {"queda" if restantes == 1 else "quedan"} {restantes} {"mes" if restantes == 1 else "meses"} del plazo máximo de {plazo}.'
        avisos.append(Aviso(
            nivel, f'{alumno.persona.nombre_completo} — {alumno.programa.siglas}',
            detalle, 'personas:detalle_estudiante', alumno.pk,
        ))
    return sorted(avisos, key=lambda a: a.nivel != 'peligro')
