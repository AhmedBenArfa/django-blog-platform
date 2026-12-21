# Démarrage rapide : lancer le site avec les données de démonstration

[← Sommaire de la documentation](README.md)

Cette page permet de lancer le projet après l'avoir téléchargé depuis GitHub, avec un site **déjà rempli de données fictives** (auteurs, articles, commentaires, « j'aime », abonnements). Il faut environ cinq minutes.

**Prérequis** : Python 3.10 ou plus récent (le projet est développé et testé avec Python 3.13). Pour cloner le dépôt avec Git, il faut aussi Git ; le téléchargement en ZIP ne le demande pas.

> La base de données et les images ne sont **pas** dans le dépôt GitHub (`db.sqlite3` et `media/` sont ignorés par Git). Après le téléchargement, la base est donc vide : c'est la commande `seed_demo` (étape 5) qui crée les données fictives.

## Les étapes (Windows, invite de commandes cmd.exe)

```bat
:: 1. Télécharger le projet
git clone https://github.com/AhmedBenArfa/django-blog-platform.git
cd django-blog-platform

:: 2. Créer et activer l'environnement virtuel (l'invite commence ensuite par « (venv) »)
python -m venv venv
venv\Scripts\activate.bat

:: 3. Installer les dépendances
pip install -r requirements.txt

:: 4. Créer le fichier de configuration .env
copy .env.example .env

:: 5. Créer la base de données, puis la remplir avec les données fictives
python manage.py migrate
python manage.py seed_demo

:: 6. (Facultatif) Créer son propre compte administrateur, pour ouvrir /admin/
python manage.py createsuperuser

:: 7. Lancer le site
python manage.py runserver
```

Ouvrir ensuite <http://127.0.0.1:8000/> dans le navigateur. Pour arrêter le serveur : **Ctrl+C** dans la fenêtre de commandes.

**Sans Git** : sur la page GitHub du dépôt, bouton **Code**, puis **Download ZIP**. Extraire l'archive, ouvrir l'invite de commandes dans le dossier extrait (par exemple `django-blog-platform-main`), puis reprendre à l'étape 2.

**Clé secrète** : le fichier `.env` copié à l'étape 4 contient une clé d'exemple qui suffit pour un essai en local. Pour une vraie clé, la générer, puis la coller après `DJANGO_SECRET_KEY=` dans `.env` (par exemple avec `notepad .env`) :

```bat
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## Ce qu'affichent les commandes

| Étape | Message attendu |
|---|---|
| 3. `pip install -r requirements.txt` | `Successfully installed …` (ou rien si tout est déjà installé) |
| 5. `python manage.py migrate` | Une liste de lignes `Applying … OK` |
| 5. `python manage.py seed_demo` | `Données de démonstration créées : 5 auteurs, 12 articles (2 brouillons), 14 commentaires, 17 « j'aime », 10 abonnements.` |
| 6. `python manage.py createsuperuser` | Questions sur le nom, l'e-mail et le mot de passe, puis `Superuser created successfully.` |
| 7. `python manage.py runserver` | `Starting development server at http://127.0.0.1:8000/` |

## Se connecter avec un compte fictif

| Compte | Mot de passe | Ce qu'il permet de voir |
|---|---|---|
| `youssef` | `demo-blog-2026` | Un brouillon dans « Mes articles », des « j'aime » déjà donnés, son fil « Mes abonnements » |
| `sarra` | `demo-blog-2026` | L'autrice la plus suivie (4 abonnés), qui peut supprimer les commentaires de ses articles |
| `ines`, `karim`, `lina` | `demo-blog-2026` | Voir la fiche [Comptes de démonstration](comptes-de-demonstration.md) |

Connexion : <http://127.0.0.1:8000/comptes/connexion/>. Ces comptes sont **fictifs**, réservés à la démonstration en local. Ils ne donnent pas accès à l'administration : pour <http://127.0.0.1:8000/admin/>, utiliser le compte créé à l'étape 6.

## Autres systèmes

| Étape | PowerShell (Windows) | Linux / macOS |
|---|---|---|
| 2. Activer l'environnement | `.\venv\Scripts\Activate.ps1` | `source venv/bin/activate` (créé avec `python3 -m venv venv`) |
| 4. Créer `.env` | `Copy-Item .env.example .env` | `cp .env.example .env` |

Toutes les autres commandes sont identiques. Si PowerShell refuse l'activation : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## En cas de problème

| Symptôme | Cause et solution |
|---|---|
| `ModuleNotFoundError: No module named 'dotenv'` (ou `'django'`) | L'environnement virtuel n'est pas activé : refaire l'étape 2. L'invite doit commencer par `(venv)`. |
| `'python' n'est pas reconnu…` | Python n'est pas installé, ou pas dans le PATH. Sous Windows, essayer `py -m venv venv` à l'étape 2. |
| `La variable DJANGO_SECRET_KEY est absente` | Le fichier `.env` n'existe pas : refaire l'étape 4 dans le dossier du projet. |
| `Les données de démonstration existent déjà.` | `seed_demo` a déjà été lancée : rien à faire. Pour repartir de zéro : `python manage.py seed_demo --reset`. |
| La page d'accueil indique « Aucun article publié » | `seed_demo` n'a pas été lancée : l'arrêter (Ctrl+C), lancer `python manage.py seed_demo`, puis relancer `runserver`. |

## Remettre les données fictives à zéro

```bat
python manage.py seed_demo --reset
```

Cette commande supprime puis recrée uniquement les comptes fictifs (e-mail en `@demo.blog.local`) et leurs contenus. Les autres comptes, dont l'administrateur créé à l'étape 6, ne sont pas touchés.
