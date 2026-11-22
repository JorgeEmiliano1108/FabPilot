"""Configuración de C-03. Todo valor que cambia entre entornos viene del entorno (ver nucleo_comun/entorno.py)."""
from datetime import timedelta
from pathlib import Path

from nucleo_comun.entorno import leer, leer_bool, leer_int

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = leer_bool("DJANGO_DEBUG", False)  # A02:2025: apagado por defecto
SECRET_KEY = leer("DJANGO_SECRET_KEY", obligatorio=True)
# DT-63: clave propia para firmar JWT de usuario. Por defecto reusa SECRET_KEY para no romper despliegues
# existentes, pero en producción se suministra un Podman secret distinto (infra/quadlet/django.container).
SIGNING_KEY = leer("DJANGO_SIGNING_KEY", defecto=SECRET_KEY)
ALLOWED_HOSTS = leer("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,django").split(",")
ADMIN_HABILITADO = leer_bool("ADMIN_HABILITADO", False)  # ADR 0010

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",  # DT-04: sin esta app la lista negra no hace nada y simplejwt no avisa
    "drf_spectacular",
    "aplicaciones.pymes",
    "aplicaciones.cuentas.apps.CuentasConfig",
    "aplicaciones.activos",
    "aplicaciones.alertas",
    "aplicaciones.paros",
    "aplicaciones.bitacora",
    "aplicaciones.internos",
    "aplicaciones.ordenes",
    "aplicaciones.notificaciones",
]
AUTH_USER_MODEL = "cuentas.Usuario"

MIDDLEWARE = [
    "nucleo_comun.middleware.CorrelacionMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

# Base de datos C-07. En producción el usuario es svc_django (SELECT/INSERT/UPDATE); las migraciones corren
# con otro usuario (migraciones_nucleo) pasando DB_USER/DB_PASSWORD_FILE distintos a un contenedor de un solo uso.
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "HOST": leer("DB_HOST", "postgres-nucleo"),
    "PORT": leer("DB_PORT", "5432"),
    "NAME": leer("DB_NAME", "nucleo"),
    "USER": leer("DB_USER", "svc_django"),
    "PASSWORD": leer("DB_PASSWORD", obligatorio=True),
    "CONN_MAX_AGE": 60,
}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_TZ = True
STATIC_URL = "/api/estaticos/"
STATIC_ROOT = BASE_DIR / "estaticos"

# Detrás del proxy C-02 (TLS termina allí). DT-05 / A02:2025: `check --deploy` sin avisos.
# El proxy fija `X-Forwarded-Proto`; con `SECURE_SSL_REDIRECT=True` Django ve el esquema real y no redirige en bucle.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# `SECURE_SSL_REDIRECT` se activa en produccion (C-02 termina TLS); en pruebas se desactiva para no redirigir el cliente de test.
SECURE_SSL_REDIRECT = leer_bool("SEGURIDAD_SSL_REDIRECT", False)
SECURE_HSTS_SECONDS = leer_int("HSTS_SECONDS", 31536000)          # 1 año [Supuesto: política del proxy]
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True
CSRF_TRUSTED_ORIGINS = [o for o in leer("CSRF_TRUSTED_ORIGINS", "https://localhost:8443").split(",") if o]
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# DT-04: política completa. Longitud mínima 12 [Supuesto: no se verificó contra NIST SP 800-63B]; no se exigen mezclas de clases de caracteres.
# DT-54 / A09:2025: registro en JSON hacia la salida estándar (lo recoge systemd/Podman). `seguridad` y `acceso` escriben el envelope
# con `request_id` desde nucleo_comun/observabilidad.py (generado desde libs/observabilidad/, S3).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "nucleo_comun.registro.FormatoJson"}},
    "handlers": {"consola": {"class": "logging.StreamHandler", "formatter": "json", "stream": "ext://sys.stdout"}},
    "root": {"handlers": ["consola"], "level": "WARNING"},
    "loggers": {"seguridad": {"level": "INFO"}, "acceso": {"level": "INFO"}, "django.request": {"level": "WARNING"}},
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
     "OPTIONS": {"user_attributes": ("email", "nombre")}},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    # Denegar por defecto (Matriz §6): toda vista declara explícitamente sus permisos.
    "DEFAULT_PERMISSION_CLASSES": ["nucleo_comun.permisos.DenegarPorDefecto"],
    # DT-64 / API4:2025: paginación en todas las listas, con tope de 100 (ni la app ni el navegador descargan tablas enteras).
    "DEFAULT_PAGINATION_CLASS": "nucleo_comun.paginacion.PaginacionDelNucleo",
    "PAGE_SIZE": 100,
    "MAX_PAGE_SIZE": 100,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "nucleo_comun.errores.manejador",
    # DT-04 / API4:2023: límite de ritmo por IP solo en acceso y refresco (las vistas declaran su alcance). [Supuesto] los valores.
    # La caché es la del proceso y gunicorn corre con 2: el límite efectivo puede llegar al doble. La garantía fuerte es el bloqueo por
    # cuenta, que vive en la base (aplicaciones/cuentas/bloqueo.py). Nginx ya limita el ritmo general de la API (20 r/s por IP).
    "DEFAULT_THROTTLE_RATES": {"acceso": leer("LIMITE_ACCESO", "20/min"), "refresco": leer("LIMITE_REFRESCO", "30/min")},
    # Detrás de C-02, que sobrescribe X-Forwarded-For con la IP real del cliente (infra/proxy/nginx.conf.tpl): se confía en 1 salto.
    "NUM_PROXIES": 1,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}
SPECTACULAR_SETTINGS = {
    "TITLE": "C-03 Núcleo y BFF",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/v1",
}

# RF-01 [meta propuesta]: acceso 15 min, refresco 8 h. Configurables (ADR 0008).
SIMPLE_JWT = {
    "SIGNING_KEY": SIGNING_KEY,
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=leer_int("JWT_ACCESO_MINUTOS", 15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(minutes=leer_int("JWT_REFRESCO_MINUTOS", 480)),
    # DT-04 / PL-09: cada refresco entrega un refresh nuevo y deja el anterior en la lista negra; uno usado o cerrado no vuelve a servir.
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": False,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "TOKEN_OBTAIN_SERIALIZER": "aplicaciones.cuentas.serializadores.TokenConRol",
}

# D-07 / ADR 0006 v2: pública Ed25519 de cada cuenta que llama al núcleo, en JWT_SA_0X_PUBLICA(_FILE).
# Una clave que no es Ed25519 impide arrancar; el error nunca muestra la clave.
def _publica(nombre):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    pem = leer(nombre)
    if pem is None:
        return None
    try:
        clave = serialization.load_pem_public_key(pem.encode())
    except (ValueError, TypeError):
        clave = None
    if not isinstance(clave, Ed25519PublicKey):
        raise RuntimeError(f"{nombre} no es una clave pública Ed25519.") from None
    return clave


CLAVES_SERVICIO = {c: v for c in ("SA-02", "SA-03") if (v := _publica(f"JWT_{c.replace('-', '_')}_PUBLICA"))}
