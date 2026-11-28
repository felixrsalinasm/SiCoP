import sys
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / '.env')

SECRET_KEY = env('SECRET_KEY')
DEBUG = env('DEBUG')
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')

# Las pruebas usan el cliente HTTP de Django; no deben depender del .env local.
EJECUTANDO_PRUEBAS = len(sys.argv) > 1 and sys.argv[1] == 'test'

# Solo debe activarse si el sistema está detrás de un proxy propio que reescribe
# X-Forwarded-For (ver apps/historial/utils.py).
CONFIAR_PROXY = env.bool('CONFIAR_PROXY', default=False)

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'apps.personas',
    'apps.programas',
    'apps.nombramientos',
    'apps.tesis',
    'apps.cuentas',
    'apps.historial',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.cuentas.context_processors.grupos_usuario',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Base de datos: SQLite por defecto (desarrollo). En producción se define DATABASE_URL,
# por ejemplo postgres://usuario:contraseña@servidor:5432/sicop
DATABASES = {
    'default': env.db('DATABASE_URL', default=f'sqlite:///{BASE_DIR / "db.sqlite3"}'),
}
DATABASES['default']['CONN_MAX_AGE'] = env.int('CONN_MAX_AGE', default=60)

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

AUTH_USER_MODEL = 'cuentas.Usuario'

# Español general: la traducción es-MX de Django escribe los meses con mayúscula
# («1 de Marzo»), contra la norma de la RAE («1 de marzo»).
LANGUAGE_CODE = 'es'
TIME_ZONE = 'America/Mexico_City'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# WhiteNoise sirve los archivos estáticos en producción (en desarrollo lo hace runserver).
if not DEBUG:
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

# Almacenamiento de estáticos: con DEBUG=False se agregan
# versiones comprimidas y con huella en el nombre (requiere collectstatic).
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {
        'BACKEND': (
            'django.contrib.staticfiles.storage.StaticFilesStorage' if DEBUG
            else 'whitenoise.storage.CompressedManifestStaticFilesStorage'
        ),
    },
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/cuentas/login/'

# Bloqueo temporal tras inicios de sesión fallidos (ver apps/cuentas/bloqueo.py).
LOGIN_MAX_INTENTOS_USUARIO = env.int('LOGIN_MAX_INTENTOS_USUARIO', default=5)
LOGIN_MAX_INTENTOS_IP = env.int('LOGIN_MAX_INTENTOS_IP', default=20)
LOGIN_MINUTOS_BLOQUEO = env.int('LOGIN_MINUTOS_BLOQUEO', default=15)

# Correo para recuperar contraseñas. Por defecto se muestra en la consola (desarrollo).
# En producción, por ejemplo: EMAIL_URL=smtp+tls://usuario:contraseña@smtp.ejemplo.mx:587
vars().update(env.email_url('EMAIL_URL', default='consolemail://'))
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='Sistema de Coordinación de Posgrado <no-responder@localhost>')
PASSWORD_RESET_TIMEOUT = 60 * 60 * 2  # El enlace de recuperación vale 2 horas.
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/cuentas/login/'

ADMIN_SITE_HEADER = "Sistema de Coordinación de Posgrado — CIC-IPN"
ADMIN_SITE_TITLE = "Administración del Sistema de Coordinación de Posgrado"
ADMIN_INDEX_TITLE = "Panel de Control"


# ---------------------------------------------------------------------------
# Seguridad en producción (se activa solo con DEBUG=False)
# ---------------------------------------------------------------------------
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])
SESSION_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_REFERRER_POLICY = 'same-origin'

if CONFIAR_PROXY:
    # El proxy termina HTTPS y avisa con este encabezado que la conexión original era segura.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

if not DEBUG:
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=not EJECUTANDO_PRUEBAS)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = env.int('SECURE_HSTS_SECONDS', default=60 * 60 * 24 * 30)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=False)
    SECURE_HSTS_PRELOAD = False

# Avisos de `check --deploy` revisados y aceptados a propósito:
# - W005: incluir subdominios en HSTS depende del dominio institucional; se activa con
#   SECURE_HSTS_INCLUDE_SUBDOMAINS=True cuando se confirme que todos usan HTTPS.
# - W021: la lista de precarga de navegadores es un compromiso permanente para el dominio.
SILENCED_SYSTEM_CHECKS = ['security.W021']
if not env.bool('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=False):
    SILENCED_SYSTEM_CHECKS.append('security.W005')
    SESSION_EXPIRE_AT_BROWSER_CLOSE = True
    SESSION_COOKIE_AGE = 60 * 60 * 8  # Una jornada de trabajo.

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'consola': {'class': 'logging.StreamHandler'}},
    'loggers': {'django': {'handlers': ['consola'], 'level': env('NIVEL_LOG', default='ERROR')}},
}
