"""
Configuration du projet « Plateforme de blog multi-utilisateurs ».

Les valeurs sensibles (SECRET_KEY, DEBUG, ALLOWED_HOSTS) sont lues depuis
le fichier .env à la racine du projet (voir .env.example).
"""

import os
from pathlib import Path

from django.contrib.messages import constants as messages
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# Dossier racine du projet (celui qui contient manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent

# Charge les variables du fichier .env dans os.environ.
load_dotenv(BASE_DIR / ".env")


# --- Sécurité -----------------------------------------------------------------

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "La variable DJANGO_SECRET_KEY est absente. "
        "Copiez .env.example en .env et renseignez une clé secrète."
    )

# DEBUG vaut True seulement si la variable vaut "true", "1" ou "yes".
DEBUG = os.environ.get("DJANGO_DEBUG", "False").lower() in ("true", "1", "yes")

# Liste d'hôtes séparés par des virgules, par exemple "localhost,127.0.0.1".
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]


# --- Applications -------------------------------------------------------------

INSTALLED_APPS = [
    # Applications fournies par Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Applications tierces
    "crispy_forms",
    "crispy_bootstrap5",
    # Applications du projet
    "accounts",
    "blog",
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
        # Templates communs du projet (base.html, templates/accounts/, templates/blog/).
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Base de données ----------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


# --- Mots de passe ------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --- Langue et fuseau horaire -------------------------------------------------

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Tunis"
USE_I18N = True
USE_TZ = True


# --- Fichiers statiques (CSS, JS) et médias (uploads) ------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"


# --- Authentification ---------------------------------------------------------

# Noms d'URL : les routes "login" seront créées à la phase 3.
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"


# --- Formulaires (django-crispy-forms) ---------------------------------------

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"


# --- Messages -----------------------------------------------------------------

# Bootstrap nomme « danger » ce que Django nomme « error » : on aligne les deux
# pour pouvoir écrire directement class="alert alert-{{ message.tags }}".
MESSAGE_TAGS = {messages.ERROR: "danger"}


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
