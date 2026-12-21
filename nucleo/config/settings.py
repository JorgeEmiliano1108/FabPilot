"""Configuración de C-03. Todo valor que cambia entre entornos viene del entorno (ver nucleo_comun/entorno.py)."""
import hashlib
import re
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlparse

from nucleo_comun.entorno import leer, leer_bool, leer_int

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = leer_bool("DJANGO_DEBUG", False)  # A02:2025: apagado por defecto
SECRET_KEY = leer("DJANGO_SECRET_KEY", obligatorio=True)
# DT-63: clave propia para firmar los JWT de usuario. Por defecto reusa SECRET_KEY para no romper
# despliegues existentes, pero producción la suministra como Podman secret separado.
SIGNING_KEY = leer("DJANGO_SIGNING_KEY", defecto=SECRET_KEY)
ALLOWED_HOSTS = leer("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,django").split(",")
ADMIN_HABILITADO = leer_bool("ADMIN_HABILITADO", False)  # ADR 0010
# DT-57: el inicio de sesión del admin comparte el bloqueo por intentos del acceso por API.
AUTHENTICATION_BACKENDS = ["aplicaciones.cuentas.respaldo_admin.RespaldoConBloqueo"]
# ADR 0050: producción arranca sin ingesta web hasta que legal apruebe el manifiesto de cada dominio.
INGESTA_HABILITADA = leer_bool("INGESTA_HABILITADA", False)
STRIPE_SANDBOX_HABILITADO = leer_bool("STRIPE_SANDBOX_HABILITADO", False)
CONVERSACION_HABILITADA = leer_bool("CONVERSACION_HABILITADA", False)  # ADR 0052
CAG_HABILITADA = leer_bool("CAG_HABILITADA", False)  # ADR 0054: precarga solo de conocimiento estable
# ADR 0042: copia enmascarada de los logs técnicos para el panel de R-05 (apagada por defecto).
REGISTRAR_LOGS_EN_BD = leer_bool("REGISTRAR_LOGS_EN_BD", False)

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
    "aplicaciones.cuentas",
    "aplicaciones.activos",
    "aplicaciones.componentes",
    "aplicaciones.alertas",
    "aplicaciones.conocimiento",  # ADR 0044: comandos de importación de Manuales (F3)
    "aplicaciones.conversaciones",  # ADR 0052: conversaciones con el Asistente
    "aplicaciones.feedback",  # ADR 0047/0052: feedback y métricas de calidad
    "aplicaciones.pagos",  # ADR 0046/0053: pago de prueba en Stripe sandbox
    "aplicaciones.paros",
    "aplicaciones.bitacora",
    "aplicaciones.internos",
    "aplicaciones.observacion",
    "aplicaciones.ordenes",
    "aplicaciones.reportes",
    "aplicaciones.notificaciones",
    "aplicaciones.mantenimiento",
]
AUTH_USER_MODEL = "cuentas.Usuario"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "nucleo_comun.correlacion.CorrelacionMiddleware",  # DT-07: X-Request-ID de extremo a extremo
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
def _configuracion_bd():
    """Render publica `connectionString` pero no `host`: la URL manda cuando está presente."""
    url = leer("DATABASE_URL")
    if url:
        partes = urlparse(url)
        return {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": partes.hostname or "",
            "PORT": str(partes.port or 5432),
            "NAME": (partes.path or "").lstrip("/"),
            "USER": unquote(partes.username or ""),
            "PASSWORD": unquote(partes.password or ""),
            "CONN_MAX_AGE": 60,
        }
    return {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": leer("DB_HOST", "postgres-nucleo"),
        "PORT": leer("DB_PORT", "5432"),
        "NAME": leer("DB_NAME", "nucleo"),
        "USER": leer("DB_USER", "svc_django"),
        "PASSWORD": leer("DB_PASSWORD", obligatorio=True),
        "CONN_MAX_AGE": 60,
    }


DATABASES = {"default": _configuracion_bd()}
# ADR 0044: base vectorial separada. En pruebas se refleja la conexión por defecto para no exigir
# el contenedor de pgvector; las consultas reales usan la base `conocimiento`.
DATABASES["conocimiento"] = {
    "ENGINE": "django.db.backends.postgresql",
    "HOST": leer("DB_CONOCIMIENTO_HOST", "postgres-conocimiento"),
    "PORT": leer("DB_CONOCIMIENTO_PORT", "5432"),
    "NAME": leer("DB_CONOCIMIENTO_NAME", "conocimiento"),
    "USER": leer("DB_CONOCIMIENTO_USER", "svc_conocimiento"),
    "PASSWORD": leer("DB_CONOCIMIENTO_PASSWORD", ""),
    "CONN_MAX_AGE": 60,
    "TEST": {"MIRROR": "default"},
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "UTC"  # ADR 0016 (DT-22): la API emite UTC con `Z`; la zona del usuario se aplica al mostrar
USE_TZ = True
STATIC_URL = "/api/estaticos/"
STATIC_ROOT = BASE_DIR / "estaticos"

# Detrás del proxy C-02 (TLS termina allí).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
# A02:2025 / DT-05: Render no tiene el proxy Nginx, así que Django también emite HSTS.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False  # solo después de confirmar que no hay subdominios HTTP
SECURE_CONTENT_TYPE_NOSNIFF = True
# DT-05: los dos avisos de `check --deploy` que se aceptan. W008: la redirección a HTTPS la hace quien termina TLS (Nginx o
# Render); las sondas internas van por HTTP dentro de la red privada. W021: ver SECURE_HSTS_PRELOAD.
# CSRF_TRUSTED_ORIGINS no hace falta: solo el admin usa cookies y es del mismo origen que su página.
SILENCED_SYSTEM_CHECKS = ["security.W008", "security.W021"]
X_FRAME_OPTIONS = "DENY"

# DT-04: política completa. Longitud mínima 12 [Supuesto: no se verificó contra NIST SP 800-63B]; no se exigen mezclas de clases de caracteres.
# DT-54 / A09:2025: registro en JSON hacia la salida estándar (lo recoge systemd/Podman). `seguridad` lo escribe nucleo_comun/registro.py.
# ADR 0042: con REGISTRAR_LOGS_EN_BD los mismos eventos se guardan enmascarados para el panel de R-05.
_manejadores_de_seguridad = ["consola", "sistema"] if REGISTRAR_LOGS_EN_BD else ["consola"]
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "nucleo_comun.registro.FormatoJson"}},
    "handlers": {
        "consola": {"class": "logging.StreamHandler", "formatter": "json", "stream": "ext://sys.stdout"},
        **({"sistema": {"()": "aplicaciones.observacion.manejador.ManejadorDeLogs"}} if REGISTRAR_LOGS_EN_BD else {}),
    },
    "root": {"handlers": ["consola"], "level": "WARNING"},
    "loggers": {
        "seguridad": {"level": "INFO", "handlers": _manejadores_de_seguridad, "propagate": False},
        "django.request": {"level": "WARNING", "handlers": _manejadores_de_seguridad, "propagate": False},
    },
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
    # DT-64 / API4:2025: ninguna lista entrega la tabla entera; tope de 100 por página.
    "DEFAULT_PAGINATION_CLASS": "nucleo_comun.paginacion.PaginacionDelNucleo",
    "PAGE_SIZE": 100,
    "MAX_PAGE_SIZE": 100,
    "DEFAULT_SCHEMA_CLASS": "nucleo_comun.errores.EsquemaConProblemas",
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

# RF-01 [meta propuesta] / DT-04 / DT-56: bloqueo por intentos (ADR 0008). `aplicaciones/cuentas/bloqueo.py` lo lee al usarlo, no al importar.
LOGIN_MAX_FALLIDOS = leer_int("LOGIN_MAX_FALLIDOS", 5)                 # por cuenta e IP
LOGIN_MAX_FALLIDOS_CUENTA = leer_int("LOGIN_MAX_FALLIDOS_CUENTA", 50)  # [Supuesto] tope global por cuenta
LOGIN_BLOQUEO_MINUTOS = leer_int("LOGIN_BLOQUEO_MINUTOS", 15)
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
def _limpiar_pem(pem: str) -> str:
    """Reconstruye un PEM deformado por un formulario web sin relajar la validación posterior."""
    pem = re.sub(r"\\+n", "\n", pem)
    pem = pem.replace("\u200b", "").replace("\ufeff", "").replace("\u00a0", " ").replace("\u202f", " ")
    if "-----BEGIN" not in pem:
        cuerpo = "".join(pem.split())
        pem = "-----BEGIN PUBLIC KEY-----\n" + "\n".join(cuerpo[i:i + 64] for i in range(0, len(cuerpo), 64)) \
            + "\n-----END PUBLIC KEY-----\n"
    return pem


def _publica(nombre):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    pem = leer(nombre)
    if pem is None:
        return None
    texto = _limpiar_pem(pem)
    try:
        clave = serialization.load_pem_public_key(texto.encode())
    except (ValueError, TypeError):
        clave = None
    if not isinstance(clave, Ed25519PublicKey):
        # Si pegaron la privada en el campo de la pública, derivamos la pública: nunca se expone la privada.
        try:
            privada = serialization.load_pem_private_key(texto.encode(), password=None)
            clave = privada.public_key() if isinstance(privada, Ed25519PrivateKey) else None
        except (ValueError, TypeError):
            clave = None
    if not isinstance(clave, Ed25519PublicKey):
        # Huella en vez del material: diagnóstico sin romper la regla de no mostrar la clave.
        raise RuntimeError(
            f"{nombre} no es una clave pública Ed25519 "
            f"(longitud={len(pem)}, Privada={'PRIVATE KEY' in pem}, "
            f"no_ascii={any(ord(c) > 127 for c in pem)}, sha256={hashlib.sha256(pem.encode()).hexdigest()[:12]})"
        ) from None
    return clave


CLAVES_SERVICIO = {c: v for c in ("SA-02", "SA-03") if (v := _publica(f"JWT_{c.replace('-', '_')}_PUBLICA"))}
