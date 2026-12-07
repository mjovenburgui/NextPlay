"""Ajustes de Django para NextPlay. Casi todo sale de variables de entorno (.env en local): base de datos, claves de
IGDB, IsThereAnyDeal, Steam y Xbox, correo y dirección pública de la web. No es de ninguna pantalla en concreto: sin
estas claves, la Ficha del juego se queda sin precios, el Catálogo sin «Traer de IGDB» y Editar perfil sin importar de
Steam o de Xbox.
"""

import os
from email.utils import parseaddr
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY is required when DJANGO_DEBUG is not 1.")
    SECRET_KEY = "dev-only-insecure-key"

ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h]
if DEBUG:
    ALLOWED_HOSTS += ["localhost", "127.0.0.1", "[::1]"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "games",
    "library",
    "social",
    "lists",
    "challenges",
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
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "accounts.context_processors.notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# PostgreSQL in production via DATABASE_URL; SQLite keeps local setup dependency-free.
# An empty DATABASE_URL (as in .env.example) also falls back to SQLite.
DATABASES = {
    "default": dj_database_url.parse(
        os.environ.get("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

AUTH_USER_MODEL = "accounts.User"

# Las reglas de las contraseñas: las de Django con los textos de NextPlay, de tú (accounts/passwords.py), en este
# orden en la ayuda y en los avisos. La del parecido mira solo el usuario y el correo, lo que se pide al registrarse.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "accounts.passwords.MinimumLengthValidator"},
    {"NAME": "accounts.passwords.NumericPasswordValidator"},
    {"NAME": "accounts.passwords.CommonPasswordValidator"},
    {
        "NAME": "accounts.passwords.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("username", "email")},
    },
]

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"

LANGUAGE_CODE = "es"
TIME_ZONE = "Europe/Madrid"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Imágenes que suben los usuarios (foto, cabecera y fondo del perfil). En local las sirve Django con
# DEBUG; en producción tiene que servirlas el servidor web o un almacenamiento externo.
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Password reset mails are printed to the console until a real provider is configured.
EMAIL_BACKEND = os.environ.get(
    "DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_DEFAULT_FROM_EMAIL", "NextPlay <no-reply@localhost>")
# Dirección pública de la web, para los enlaces de los correos que se mandan sin petición (avisos de precio).
SITE_URL = os.environ.get("SITE_URL", "http://localhost:8000").rstrip("/")
# Avisos push (accounts.push): las claves VAPID de NextPlay, que genera «manage.py vapid_keys». Sin ellas, los avisos
# solo llegan a la campana y por correo. VAPID_SUBJECT es a quién escriben los servicios push si algo va mal con
# nuestros avisos: un mailto: o una web https.
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
VAPID_SUBJECT = os.environ.get("VAPID_SUBJECT", "") or f"mailto:{parseaddr(DEFAULT_FROM_EMAIL)[1]}"
# Formulario caducado (falla la comprobación CSRF): página propia, con la cabecera y la sesión de siempre.
CSRF_FAILURE_VIEW = "config.views.csrf_failure"

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# IGDB uses Twitch application credentials: https://api-docs.igdb.com/#account-creation
IGDB_CLIENT_ID = os.environ.get("IGDB_CLIENT_ID", "")
IGDB_CLIENT_SECRET = os.environ.get("IGDB_CLIENT_SECRET", "")

# Store prices come from IsThereAnyDeal: https://docs.isthereanydeal.com/
ITAD_API_KEY = os.environ.get("ITAD_API_KEY", "")
ITAD_COUNTRY = os.environ.get("ITAD_COUNTRY", "ES")

# Clave de la Web API de Steam (https://steamcommunity.com/dev/apikey) para leer la biblioteca de las
# cuentas vinculadas. Vincular la cuenta usa el inicio de sesión OpenID de Steam y no necesita clave.
STEAM_API_KEY = os.environ.get("STEAM_API_KEY", "")

# Aplicación de Azure (https://portal.azure.com › Registros de aplicaciones) para el inicio de sesión
# con cuenta Microsoft e importar los juegos de Xbox. Tipo de cuenta: «Solo cuentas Microsoft personales».
XBOX_CLIENT_ID = os.environ.get("XBOX_CLIENT_ID", "")
XBOX_CLIENT_SECRET = os.environ.get("XBOX_CLIENT_SECRET", "")
