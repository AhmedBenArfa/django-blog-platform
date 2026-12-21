# Phase 1 — Installation et configuration

[← Sommaire de la documentation](README.md)

## 1. Objectif de la phase

Poser les fondations du projet avant d'écrire la moindre fonctionnalité :

- créer le projet Django `config` et les deux applications `accounts` (comptes) et `blog` (articles) ;
- configurer Django pour un site en français (langue, fuseau horaire de Tunis) avec une base SQLite ;
- organiser les templates, les fichiers statiques (CSS) et les médias (images envoyées par les utilisateurs) ;
- sortir la clé secrète du code en la lisant dans un fichier `.env` non versionné ;
- disposer d'un gabarit de page commun (`base.html`) avec Bootstrap 5.3 et d'une page d'accueil provisoire.

## 2. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `manage.py` | Point d'entrée des commandes Django (`runserver`, `migrate`, `test`…). Généré par `django-admin startproject`. |
| `config/settings.py` | Réglages du projet : applications installées, base de données, langue, templates, fichiers statiques et médias, lecture du `.env`. |
| `config/urls.py` | Table de routage principale : l'administration et les routes de l'application `blog`. |
| `config/wsgi.py`, `config/asgi.py` | Points d'entrée pour un serveur de production (générés, non modifiés). |
| `accounts/`, `blog/` | Les deux applications, générées par `manage.py startapp`. Encore vides à ce stade. |
| `blog/urls.py` | Routes de l'application blog : la page d'accueil provisoire. |
| `templates/base.html` | Gabarit commun : barre de navigation, zone des messages, pied de page, Bootstrap. |
| `templates/blog/home.html` | Page d'accueil provisoire (remplacée par la liste des articles en phase 4). |
| `static/css/style.css` | Petits ajustements visuels en plus de Bootstrap. |
| `blog/tests.py` | Premiers tests : la page d'accueil répond et charge Bootstrap. |
| `requirements.txt` | Liste des dépendances avec leurs versions exactes. |
| `.env.example` | Modèle du fichier `.env`, versionné, sans vraie clé. |
| `.env` | Vraies valeurs locales (clé secrète…). **Jamais versionné.** |
| `.gitignore` | Fichiers que Git doit ignorer : `.env`, `venv/`, `media/`, `db.sqlite3`, `__pycache__/`… |

## 3. Explication du code

### Lecture du fichier `.env` (`config/settings.py`)

```python
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent   # dossier qui contient manage.py
load_dotenv(BASE_DIR / ".env")                       # copie les lignes du .env dans os.environ

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "La variable DJANGO_SECRET_KEY est absente. "
        "Copiez .env.example en .env et renseignez une clé secrète."
    )
```

- `BASE_DIR` est calculé à partir de l'emplacement de `settings.py` : le projet fonctionne quel que soit le dossier où il est cloné.
- `load_dotenv()` lit le fichier `.env` et place chaque variable dans l'environnement du processus.
- **Pourquoi s'arrêter si la clé manque ?** Sans clé, Django ne peut pas signer les sessions ni les jetons CSRF. Mieux vaut un message clair au démarrage qu'une erreur obscure plus tard.
- **Pourquoi une clé hors du code ?** Le dépôt est public sur GitHub : une clé écrite dans `settings.py` serait visible par tout le monde.

```python
DEBUG = os.environ.get("DJANGO_DEBUG", "False").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
```

- `DEBUG` vaut `False` par défaut : en cas d'oubli, on tombe sur le réglage le plus sûr (pas de pages d'erreur détaillées exposées).
- Une variable d'environnement est toujours une chaîne : on la convertit en booléen en comparant à `"true"`, `"1"` ou `"yes"`.
- `ALLOWED_HOSTS` transforme `"localhost,127.0.0.1"` en liste `["localhost", "127.0.0.1"]`, en ignorant les espaces et les éléments vides.

### Applications, langue et fichiers (`config/settings.py`)

```python
INSTALLED_APPS = [
    "django.contrib.admin", ...,       # applications fournies par Django
    "crispy_forms", "crispy_bootstrap5",  # mise en forme des formulaires
    "accounts", "blog",                # nos applications
]

TEMPLATES = [{ ..., "DIRS": [BASE_DIR / "templates"], "APP_DIRS": True, ... }]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Tunis"
USE_TZ = True

STATICFILES_DIRS = [BASE_DIR / "static"]   # nos fichiers CSS / JS
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"            # fichiers envoyés par les utilisateurs
```

- Une application n'est prise en compte (modèles, templates, admin) que si elle figure dans `INSTALLED_APPS`.
- `DIRS` indique un dossier de templates commun à tout le projet. C'est plus simple à parcourir qu'un dossier de templates caché dans chaque application.
- `LANGUAGE_CODE = "fr-fr"` traduit automatiquement l'administration, les messages d'erreur des formulaires et les dates.
- `USE_TZ = True` : les dates sont stockées en UTC dans la base et affichées à l'heure de Tunis.
- **Statique ou média ?** Les fichiers statiques sont écrits par le développeur et versionnés. Les médias sont envoyés par les utilisateurs et ne sont jamais versionnés.

```python
MESSAGE_TAGS = {messages.ERROR: "danger"}
```

Django appelle « error » ce que Bootstrap appelle « danger ». Cette correspondance permet d'écrire directement `class="alert alert-{{ message.tags }}"` dans le template.

### Routage (`config/urls.py`)

```python
urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("blog.urls")),   # le reste est délégué à l'application blog
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

- `include()` délègue une partie des adresses à une application : chaque application garde ses propres routes.
- En développement, Django sert lui-même les médias. En production, ce rôle revient au serveur web, d'où la condition sur `DEBUG`.

### Page d'accueil provisoire (`blog/urls.py`)

```python
path("", TemplateView.as_view(template_name="blog/home.html"), name="home"),
```

`TemplateView` est une vue générique qui se contente d'afficher un template : aucune fonction à écrire. Le nom `home` permet ensuite d'écrire `{% url 'home' %}` partout, au lieu de l'adresse en dur.

### Gabarit commun (`templates/base.html`)

```django
{% load static %}
<link rel="stylesheet"
      href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
      integrity="sha384-QWTKZyjp..." crossorigin="anonymous">
<link rel="stylesheet" href="{% static 'css/style.css' %}">
...
{% for message in messages %}
    <div class="alert alert-{{ message.tags|default:'info' }} alert-dismissible fade show" role="alert">
        {{ message }}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Fermer"></button>
    </div>
{% endfor %}

{% block content %}{% endblock %}
```

- **Bootstrap via CDN** : rien à installer. L'attribut `integrity` contient l'empreinte du fichier attendu, et le navigateur refuse le fichier si le CDN en sert un autre (protection contre un fichier modifié).
- `{% static %}` construit l'adresse d'un fichier statique à partir de `STATIC_URL`.
- La boucle sur `messages` affiche les messages de confirmation (« Article enregistré »…) sous forme d'alertes Bootstrap que l'on peut fermer.
- `{% block content %}` est une zone que chaque page remplit : c'est l'héritage de templates.

## 4. Notions Django expliquées simplement

- **Projet et application** : le projet (`config`) contient la configuration globale. Une application (`accounts`, `blog`) est un module qui regroupe une fonctionnalité : modèles, vues, templates, tests.
- **settings.py** : le tableau de bord du projet. Tout réglage (base, langue, applications) s'y trouve.
- **URLconf** : la liste des adresses du site et de la vue appelée pour chacune. `name=` donne un nom à une route pour ne jamais écrire d'adresse en dur.
- **Vue** : le code qui reçoit une requête et renvoie une réponse. `TemplateView` est la plus simple : elle affiche un template.
- **Héritage de templates** : `base.html` définit la structure et des `{% block %}`. Une page fait `{% extends "base.html" %}` et ne remplit que ses blocs.
- **Fichiers statiques et médias** : les fichiers du site d'un côté, les fichiers des utilisateurs de l'autre.
- **Framework de messages** : un message ajouté dans une vue est affiché une seule fois, à la page suivante.
- **Migrations** : `migrate` crée les tables nécessaires aux applications de Django (utilisateurs, sessions, administration).

## 5. Commandes PowerShell

| Commande | Ce qu'elle fait | Résultat attendu |
|---|---|---|
| `python -m venv venv` | Crée un environnement Python isolé dans `venv/`. | Un dossier `venv/` apparaît. |
| `.\venv\Scripts\Activate.ps1` | Active l'environnement : `python` et `pip` utilisent désormais `venv/`. | L'invite commence par `(venv)`. |
| `pip install -r requirements.txt` | Installe Django, crispy-forms, Pillow, python-dotenv… | `Successfully installed ...` |
| `Copy-Item .env.example .env` | Crée le fichier `.env` local à partir du modèle. | Un fichier `.env` apparaît. |
| `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` | Génère une clé secrète aléatoire, à coller dans `.env`. | Une chaîne de 50 caractères. |
| `python manage.py check` | Vérifie la configuration sans lancer le serveur. | `System check identified no issues (0 silenced).` |
| `python manage.py migrate` | Crée la base `db.sqlite3` et ses tables. | Une liste de lignes `Applying ... OK`. |
| `python manage.py test` | Lance les tests automatiques. | `OK` (2 tests à la fin de cette phase). |
| `python manage.py runserver` | Démarre le serveur de développement. | `Starting development server at http://127.0.0.1:8000/` |

## 6. Comment voir le résultat

1. Lancer `python manage.py runserver`.
2. Ouvrir <http://127.0.0.1:8000/> : la barre de navigation sombre, le message de bienvenue et le pied de page doivent s'afficher avec le style Bootstrap.
3. Réduire la largeur de la fenêtre : la barre de navigation se replie en menu (bouton « hamburger »).
4. Ouvrir <http://127.0.0.1:8000/admin/> : la page de connexion de l'administration est en français.
5. Tester la sécurité de la configuration : renommer temporairement `.env`, puis lancer `python manage.py check`. Le message « La variable DJANGO_SECRET_KEY est absente » doit apparaître. Remettre ensuite le fichier en place.

## 7. Tests de la phase

Fichier : `blog/tests.py`, classe `HomePageTests`.

| Test | Ce qu'il vérifie |
|---|---|
| `test_home_page_status_and_templates` | La page d'accueil répond 200 et utilise bien `base.html`. |
| `test_base_template_loads_bootstrap_and_icons` | La page charge Bootstrap 5.3 et Bootstrap Icons, et déclare la langue française (`<html lang="fr">`). |

```powershell
python manage.py test blog.tests.HomePageTests -v 2
```

## 8. Questions possibles à l'oral

**Quelle différence entre un projet et une application Django ?**
Le projet est la configuration d'ensemble (réglages, URL principales). Une application est une brique fonctionnelle réutilisable. Ici, `accounts` gère les utilisateurs et `blog` les articles : chacune a ses modèles, ses vues et ses tests.

**Pourquoi la clé secrète n'est-elle pas dans `settings.py` ?**
Parce que le code est public. La clé sert à signer les sessions et les jetons CSRF : la connaître permettrait de forger des sessions. Elle reste dans `.env`, ignoré par Git, et `.env.example` montre seulement quelles variables définir.

**Pourquoi `DEBUG` vaut-il `False` par défaut ?**
En mode débogage, une erreur affiche le code, les réglages et les variables. En production, ce serait une fuite d'informations. Le réglage sûr est donc celui qu'on obtient en cas d'oubli.

**Quelle différence entre fichiers statiques et médias ?**
Les statiques (CSS, JavaScript, logos) font partie du code et sont versionnés. Les médias (avatars, images d'articles) sont envoyés par les utilisateurs : ils ne sont pas versionnés et doivent être traités comme des données non fiables.

**À quoi sert l'attribut `integrity` sur les liens du CDN ?**
C'est l'empreinte (hash SHA-384) du fichier attendu. Si le CDN servait un fichier modifié, le navigateur refuserait de le charger.

**Pourquoi SQLite ?**
C'est la base par défaut de Django : un simple fichier, sans serveur à installer. C'est idéal pour un projet de cours. Grâce à l'ORM, passer plus tard à PostgreSQL ne demanderait que de changer `DATABASES`.
