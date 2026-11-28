"""Etiquetas legibles para los campos de los formularios.

Django genera la etiqueta a partir del nombre del campo ("fecha_ingreso_ipn"
se muestra como "Fecha ingreso ipn"). Este diccionario la sustituye solo en la
interfaz; no modifica los modelos ni requiere migraciones.
"""

ETIQUETAS = {
    'paterno': 'Apellido paterno',
    'materno': 'Apellido materno',
    'email': 'Correo electrónico',
    'telefono': 'Teléfono',
    'genero': 'Género',
    'fecha_nacimiento': 'Fecha de nacimiento',
    'rfc': 'RFC',
    'curp': 'CURP',
    'cvu': 'CVU',
    'matricula': 'Matrícula',
    'generacion': 'Generación',
    'fecha_ingreso': 'Fecha de ingreso',
    'fecha_egreso': 'Fecha de egreso',
    'grado_academico': 'Grado académico',
    'numero_empleado': 'Número de empleado',
    'fecha_ingreso_ipn': 'Fecha de ingreso al IPN',
    'fecha_ingreso_cic': 'Fecha de ingreso al CIC',
    'es_externo': 'Es externo',
    'jefe': 'Jefe de laboratorio',
    'duracion_maxima_meses': 'Duración máxima (meses)',
    'url_doc_base': 'URL del documento base',
    'fecha_creacion': 'Fecha de creación',
    'fecha_inicio': 'Fecha de inicio',
    'fecha_fin': 'Fecha de fin',
    'fecha_emision': 'Fecha de emisión',
    'fecha_vencimiento': 'Fecha de vencimiento',
    'descripcion': 'Descripción',
    'fecha_asignacion': 'Fecha de asignación',
    'tipo_direccion': 'Tipo de dirección',
    'tipo_examen': 'Tipo de examen',
    'fecha_examen': 'Fecha del examen',
    'titulo': 'Título',
    'fecha_registro': 'Fecha de registro',
    'fecha_termino': 'Fecha de término',
}


class EtiquetasMixin:
    """Aplica ETIQUETAS a los campos del formulario que las tengan definidas."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            if nombre in ETIQUETAS:
                campo.label = ETIQUETAS[nombre]


class EtiquetasVistaMixin:
    """Para vistas genéricas que declaran `fields` sin un formulario propio."""

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for nombre, campo in form.fields.items():
            if nombre in ETIQUETAS:
                campo.label = ETIQUETAS[nombre]
        return form
