<div align="center">

# SiCoP — Sistema de Coordinación de Posgrado

[![Pruebas](https://github.com/felixrsalinasm/SiCoP/actions/workflows/pruebas.yml/badge.svg)](https://github.com/felixrsalinasm/SiCoP/actions/workflows/pruebas.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Licencia](https://img.shields.io/badge/Licencia-MIT-lightgrey)

Sistema web para la gestión administrativa de los programas de posgrado del
**Centro de Investigación en Computación (CIC) del Instituto Politécnico Nacional (IPN)**.

</div>

## Descripción

SiCoP concentra la información administrativa de los programas de posgrado del CIC-IPN
(Maestría en Ciencias en Computación, Doctorado en Ciencias en Computación y Doctorado
Directo en Ciencias en Computación). Registra profesores, alumnos, nombramientos, tesis,
comités tutoriales y jurados de examen, y valida las reglas del Reglamento de Estudios de
Posgrado del IPN, como el número de directores por tesis o la integración de los jurados.

## Funciones principales

- **Personas:** registro de profesores y alumnos a partir de su correo, para no duplicar a quien ya existe.
- **Programas:** programas de posgrado, laboratorios y el historial de coordinadores de cada programa.
- **Nombramientos:** catálogo de tipos, vigencias, oficio adjunto en PDF y vinculación con profesores y programas.
- **Tesis:** directores, comités tutoriales y jurados de examen, con registro de resultados.
- **Exportación:** listados de profesores, estudiantes y nombramientos en CSV, listos para Excel.
- **Bajas sin pérdida de información:** profesores, alumnos, programas, coordinadores, directores y comités se dan de baja en lugar de borrarse, para conservar el expediente.
- **Avisos:** nombramientos por vencer y alumnos cerca o fuera del plazo máximo que marca el Reglamento, visibles desde el panel de inicio.
- **Usuarios:** el administrador crea cuentas, asigna roles, restablece contraseñas y desactiva usuarios desde la propia plataforma. Cada usuario puede cambiar su contraseña o recuperarla por correo.
- **Historial de cambios:** auditoría de quién hizo cada alta, edición, baja o eliminación, con fecha e IP. En cada edición registra qué campos cambiaron, con su valor anterior y el nuevo; cuando algo se elimina, guarda una copia de sus datos.
- **Interfaz responsiva:** se adapta a celulares desde 320 px de ancho, tabletas y monitores; los textos van justificados con división de palabras en español.

## Roles

| Rol | Puede hacer |
|---|---|
| **Administrador** | Todo: usuarios, catálogos, programas, laboratorios, coordinadores, eliminaciones e historial de cambios. |
| **Coordinador** | Consulta de los alumnos, tesis, comités, jurados y avisos **del programa que coordina**, además de profesores, laboratorios y nombramientos; puede dar de baja temporal a sus alumnos. No crea ni edita registros. |
| **Secretaria** | Altas y ediciones de personas, nombramientos y tesis; exportación a CSV. |
| **Profesor** | Consulta **solo de las tesis en las que participa** (como director, miembro del comité o sinodal) y de su propia ficha. |

Cada vista valida el rol en el servidor: si un usuario intenta abrir una página que no le corresponde, recibe un error 403.

**Privacidad.** Además del rol, cada consulta se filtra según lo que le corresponde al usuario: un coordinador no ve alumnos de otros programas y un profesor no ve tesis ajenas, ni en los listados ni en las exportaciones. Si intenta abrir directamente la dirección de un registro fuera de su alcance, el sistema responde que no existe (404). El listado general de personas, con datos como CURP y RFC, es exclusivo de los roles «Administrador» y «Secretaria». La lógica está en `apps/cuentas/alcance.py`.

## Seguridad

- Los archivos adjuntos se validan por extensión, tamaño y contenido: los oficios deben ser PDF de hasta 5 MB y las fotos, JPG o PNG de hasta 2 MB.
- Los oficios no se publican en una carpeta abierta: solo los descargan usuarios con permiso.
- Tras 5 intentos fallidos de inicio de sesión, la cuenta se bloquea 15 minutos; una misma IP se bloquea tras 20 intentos, para no afectar a toda una oficina por los errores de una persona.
- Las contraseñas deben cumplir las reglas de seguridad de Django y nunca se guardan en el historial.
- Con `DEBUG=False` se activan HTTPS obligatorio, cookies seguras, HSTS y protección contra *clickjacking*; la sesión expira al cerrar el navegador o tras 8 horas.
- Un registro solo puede eliminarse si nada depende de él; por ejemplo, una persona registrada como profesor o alumno se da de baja, no se elimina.
- La IP del historial se toma de la conexión directa, que el usuario no puede alterar. Si el sistema se publica detrás de un proxy propio (por ejemplo, Nginx), pon `CONFIAR_PROXY=True` en `.env` para usar la IP que reporta el proxy.

## Tecnologías

- Python 3.12 o superior
- Django 5.2 LTS
- SQLite en desarrollo; PostgreSQL en producción
- WhiteNoise para los archivos estáticos
- HTML, CSS y JavaScript propios, sin frameworks externos (`static/css/sicop.css`, `static/js/sicop.js`)

## Estructura del proyecto

```
SiCoP/
├── apps/
│   ├── cuentas/        Autenticación, roles, etiquetas y validación de archivos
│   ├── personas/       Profesores y alumnos
│   ├── programas/      Programas, laboratorios y coordinadores
│   ├── nombramientos/  Nombramientos y tipos
│   ├── tesis/          Tesis, directores, comités y jurados
│   └── historial/      Auditoría de cambios, bajas y eliminaciones
├── config/             Configuración de Django
├── scripts/            Datos de prueba
├── static/             Estilos (css/) y JavaScript (js/)
└── templates/          Plantillas HTML
```

## Instalación

Requisitos: Python 3.12 o superior y Git. En Windows (PowerShell):

```powershell
git clone https://github.com/felixrsalinasm/SiCoP.git
cd SiCoP
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python scripts/datos_prueba.py
python manage.py runserver
```

En Linux o macOS usa `source venv/bin/activate` y `cp .env.example .env`.

Abre http://127.0.0.1:8000 e inicia sesión con alguno de los usuarios de prueba.

## Puesta en producción

En un servidor Linux con PostgreSQL y HTTPS (por ejemplo, Nginx como proxy):

1. Crea la base de datos y configura `.env`:

   ```ini
   SECRET_KEY=<clave aleatoria>
   DEBUG=False
   ALLOWED_HOSTS=sicop.ejemplo.ipn.mx
   CSRF_TRUSTED_ORIGINS=https://sicop.ejemplo.ipn.mx
   DATABASE_URL=postgres://sicop:<contraseña>@localhost:5432/sicop
   CONFIAR_PROXY=True
   EMAIL_URL=smtp+tls://usuario:contraseña@smtp.ejemplo.mx:587
   DEFAULT_FROM_EMAIL=Sistema de Coordinación de Posgrado <no-responder@ejemplo.ipn.mx>
   ```

   `EMAIL_URL` es necesario para que los usuarios recuperen su contraseña por correo. Sin él, los correos solo se muestran en la consola del servidor.

2. Instala, revisa y prepara:

   ```bash
   pip install -r requirements.txt gunicorn
   python manage.py check --deploy
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   gunicorn config.wsgi --bind 127.0.0.1:8000
   ```

Los grupos de permisos se crean automáticamente al migrar. Con el superusuario se entra a la plataforma y se dan de alta los demás usuarios desde **Sistema → Usuarios**. **No ejecutes `datos_prueba.py` en producción**: crea usuarios con contraseñas conocidas.

Los archivos subidos se guardan en `media/`; inclúyelos en los respaldos junto con la base de datos.

## Usuarios de prueba (solo para desarrollo)

Se crean al ejecutar `python scripts/datos_prueba.py`.

| Rol | Usuario | Contraseña |
|---|---|---|
| Administrador de Django | admin | Admin1234! |
| Administrador | administrador1 | Adm1n1234! |
| Secretaria | secretaria1 | Secr1234! |
| Profesor | profesor1 | Prof1234! |
| Profesor | profesor2 | Prof1234! |
| Coordinador | coordinador1 | Coord1234! |

## Pruebas

```powershell
python manage.py test apps
```

Las pruebas cubren permisos por rol, privacidad (qué ve cada coordinador y profesor), gestión de usuarios, bloqueo de inicio de sesión, cambio y recuperación de contraseña, avisos, altas, ediciones, bajas y eliminaciones, validación y descarga de archivos, la bitácora, exportaciones y las validaciones del reglamento. Además, recorren todas las páginas del sistema con cada rol para comprobar que se muestren sin errores. GitHub las ejecuta automáticamente en cada cambio con SQLite (Python 3.12 y 3.13) y con PostgreSQL en configuración de producción, incluida la revisión `check --deploy`.

## Licencia

Distribuido bajo la licencia MIT. Consulta el archivo [LICENSE](LICENSE).
