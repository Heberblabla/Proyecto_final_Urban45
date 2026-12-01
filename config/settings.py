"""
Archivo: config/settings.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Curso: Lenguajes de Programación - UTP
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Configuración principal de Django para Urban 45.
             Define la carga opcional de archivo .env, las aplicaciones
             modulares por paquetes (apps/), rutas de autenticación,
             plantillas HTML (templates/), estáticos (static/), multimedia
             (media/) y conexión dual PostgreSQL / SQLite local.
"""

import os
from pathlib import Path

# Ruta raíz del proyecto (carpeta proyecto_urban45/)
BASE_DIR = Path(__file__).resolve().parent.parent


def _cargar_variables_entorno(ruta_env):
    """Carga pares CLAVE=VALOR desde un archivo .env local sin sobrescribir entorno."""
    if not ruta_env.exists():
        return
    for linea in ruta_env.read_text(encoding="utf-8").splitlines():
        linea_limpia = linea.strip()
        if not linea_limpia or linea_limpia.startswith("#") or "=" not in linea_limpia:
            continue
        clave, valor = linea_limpia.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        if clave:
            os.environ.setdefault(clave, valor)


_cargar_variables_entorno(BASE_DIR / ".env")

# Clave de desarrollo (en producción se lee desde variable de entorno)
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "urban45-clave-desarrollo-utp-no-usar-en-produccion",
)

# Modo depuración activado durante el desarrollo del proyecto
DEBUG = True

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]


# Aplicaciones registradas siguiendo la arquitectura por paquetes del curso
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Paquetes propios de Urban 45
    "apps.nucleo",
    "apps.clientes",
    "apps.membresias",
    "apps.entrenamientos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.nucleo.context_processors.datos_globales_urban45",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# Configuración de Base de Datos:
# Definir USAR_POSTGRESQL=1 y DB_PASSWORD (en terminal o en archivo .env) para PostgreSQL 18.
# Si no está activa, usa SQLite local para facilitar pruebas rápidas y CI sin servidor externo.
if os.environ.get("USAR_POSTGRESQL") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "urban45_db"),
            "USER": os.environ.get("DB_USER", "postgres"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db_urban45_local.sqlite3",
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Configuración de Autenticación (Django Auth)
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "panel_principal"
LOGOUT_REDIRECT_URL = "login"


# Idioma y zona horaria de Perú
LANGUAGE_CODE = "es-pe"
TIME_ZONE = "America/Lima"
USE_I18N = True
USE_TZ = True


# Archivos estáticos (CSS, JavaScript e imágenes de diseño)
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

# Archivos subidos por usuarios (avatares o comprobantes futuros)
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
