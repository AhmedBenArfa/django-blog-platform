# Plateforme de blog multi-utilisateurs

Application web Django où chaque utilisateur peut publier des articles, commenter, aimer les articles des autres, gérer son profil et suivre ses auteurs préférés pour retrouver leurs publications dans un fil personnalisé.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)

> Projet réalisé en binôme par **Ahmed Ben Arfa** et **Hager Khlas** dans le cadre du cours de **Programmation web** à **ESPRIT**, développé phase par phase. La feuille de route ci-dessous indique ce qui est déjà en place et ce qui reste à venir.

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Feuille de route](#feuille-de-route)
- [Stack technique](#stack-technique)
- [Installation](#installation)
  - [Créer le superutilisateur](#créer-le-superutilisateur-administrateur)
- [Variables d'environnement](#variables-denvironnement)
- [Structure du projet](#structure-du-projet)
- [Modèle de données](#modèle-de-données)
- [Règles métier](#règles-métier)
- [Tests](#tests)
- [Documentation](#documentation)
- [Captures d'écran](#captures-décran)
- [Auteurs](#auteurs)

---

## Fonctionnalités

### Déjà disponibles

- **Inscription** avec e-mail obligatoire et unique (insensible à la casse), prénom et nom facultatifs, puis connexion automatique.
- **Connexion** avec retour vers la page demandée (paramètre `next`) et **déconnexion** sécurisée (requête POST avec jeton CSRF).
- **Profil créé automatiquement** pour chaque nouvel utilisateur.
- **Articles** : page d'accueil paginée des articles publiés (6 par page, avec nombre de « j'aime » et de commentaires), page de détail, rédaction avec image de couverture facultative, modification, suppression après confirmation.
- **Brouillons** : un article est créé en brouillon par défaut ; il n'est visible que par son auteur (erreur 404 pour les autres) et apparaît dans la page « Mes articles ».
- **Permissions** : seul l'auteur peut modifier ou supprimer son article (erreur 403 pour un autre utilisateur, redirection vers la connexion pour un visiteur).
- **Commentaires** : affichage sous chaque article dans l'ordre chronologique, ajout par les utilisateurs connectés (2 000 caractères au maximum, page réaffichée avec le texte saisi en cas d'erreur), suppression par l'auteur du commentaire ou par l'auteur de l'article, après confirmation.
- **« J'aime » sans rechargement** : bouton en bascule sur la page d'un article publié, envoyé en JavaScript natif (`fetch` avec jeton CSRF) vers une vue JSON ; le compteur et le bouton se mettent à jour instantanément. Sans JavaScript, le même bouton fonctionne en rechargeant la page.
- **Profils** : page publique de chaque auteur (avatar, nom, date d'inscription, biographie, nombre d'articles publiés, d'abonnés et d'abonnements, articles publiés paginés) ; modification de son prénom, de son nom, de sa biographie (500 caractères au maximum) et de son avatar (2 Mo au maximum) sur une seule page, le nom d'utilisateur et l'e-mail restant non modifiables ; avatars et liens vers les profils dans la barre de navigation, sur les cartes d'articles, en haut des articles et dans les commentaires.
- **Abonnements** : bouton Suivre / Abonné sur la page d'un auteur, en bascule et sans rechargement (`fetch` avec jeton CSRF, fonctionnement de secours sans JavaScript) ; impossible de se suivre soi-même ; listes publiques des abonnés et des abonnements ; fil « Mes abonnements » avec les articles publiés des auteurs suivis.
- **Nettoyage des images** : le fichier d'une image de couverture ou d'un avatar est supprimé du disque quand il est remplacé ou retiré, ou quand l'article ou l'utilisateur est supprimé, uniquement après validation de la transaction.
- **Modèles de données complets** : profils, abonnements, articles, commentaires et « j'aime », avec contraintes en base de données.
- **Slug d'article automatique** à partir du titre (accents supprimés, suffixe `-2`, `-3`… en cas de doublon).
- **Interface d'administration** pour tous les modèles : listes, recherche, filtres, compteurs de « j'aime » et de commentaires.
- **Interface en français** (Bootstrap 5.3, Bootstrap Icons), messages de confirmation affichés en alertes.

### À venir

- Recherche d'articles, pages d'erreur personnalisées, données de démonstration.

---

## Feuille de route

- [x] **Phase 1 — Installation et configuration** : projet `config`, applications `accounts` et `blog`, réglages (SQLite, français, fuseau `Africa/Tunis`, fichiers statiques et médias, crispy-forms), clé secrète dans `.env`, gabarit de base Bootstrap.
- [x] **Phase 2 — Modèles** : `Profile`, `Follow`, `Article`, `Comment`, `Like`, migrations, administration, signal de création du profil, tests des modèles.
- [x] **Phase 3 — Authentification** : inscription, connexion, déconnexion en POST, templates Bootstrap + crispy.
- [x] **Phase 4 — Articles (CRUD)** : liste paginée, détail, création, édition, suppression, brouillons, permissions de l'auteur.
- [x] **Phase 5 — Commentaires** : formulaire sous l'article, affichage, suppression selon les règles métier.
- [x] **Phase 6 — « J'aime » en JavaScript** : vue JSON, `fetch` avec jeton CSRF, compteur mis à jour sans rechargement, fonctionnement sans JavaScript.
- [x] **Phase 7 — Profils** : page publique d'un auteur, modification de la bio et de l'avatar.
- [x] **Phase 8 — Abonnements** : suivre / ne plus suivre en `fetch`, listes d'abonnés et d'abonnements, fil des auteurs suivis.
- [ ] **Phase 9 — Finitions** : recherche, pagination, pages 404/403, favicon, commande `seed_demo`, captures d'écran, tests finaux.

---

## Stack technique

| Élément | Choix |
|---|---|
| Langage | Python 3.13 |
| Framework | Django 5.2 LTS |
| Base de données | SQLite |
| Formulaires | Django Forms / ModelForms, `django-crispy-forms`, `crispy-bootstrap5` |
| Interface | Bootstrap 5.3 et Bootstrap Icons (via CDN), `static/css/style.css` |
| JavaScript | JavaScript natif (API `fetch`), sans bibliothèque : `static/js/likes.js`, `static/js/follow.js` |
| Images | Pillow (avatars et images de couverture) |
| Configuration | `python-dotenv` (lecture du fichier `.env`) |

Les versions exactes des dépendances sont figées dans [`requirements.txt`](requirements.txt).

---

## Installation

**Prérequis** : Python 3.10 ou plus récent (minimum requis par Django 5.2 ; le projet est développé et testé avec Python 3.13) et Git.

### Windows (PowerShell)

```powershell
# 1. Cloner le dépôt
git clone https://github.com/AhmedBenArfa/django-blog-platform.git
cd django-blog-platform

# 2. Créer et activer l'environnement virtuel
python -m venv venv
.\venv\Scripts\Activate.ps1
# Si l'activation est refusée : Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Créer le fichier .env à partir du modèle
Copy-Item .env.example .env

# 5. Générer une clé secrète, puis la coller dans .env (DJANGO_SECRET_KEY=...)
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# 6. Créer la base de données et un administrateur (voir « Créer le superutilisateur » ci-dessous)
python manage.py migrate
python manage.py createsuperuser

# 7. Lancer le serveur de développement
python manage.py runserver
```

### Linux / macOS

```bash
# 1. Cloner le dépôt
git clone https://github.com/AhmedBenArfa/django-blog-platform.git
cd django-blog-platform

# 2. Créer et activer l'environnement virtuel
python3 -m venv venv
source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Créer le fichier .env à partir du modèle
cp .env.example .env

# 5. Générer une clé secrète, puis la coller dans .env (DJANGO_SECRET_KEY=...)
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# 6. Créer la base de données et un administrateur (voir « Créer le superutilisateur » ci-dessous)
python manage.py migrate
python manage.py createsuperuser

# 7. Lancer le serveur de développement
python manage.py runserver
```

Le site est ensuite accessible sur <http://127.0.0.1:8000/>.

| Page | Adresse |
|---|---|
| Accueil (articles publiés) | `/` |
| Écrire un article | `/ecrire/` |
| Mes articles (brouillons compris) | `/mes-articles/` |
| Détail d'un article | `/articles/<slug>/` |
| Modifier / supprimer un article | `/articles/<slug>/modifier/`, `/articles/<slug>/supprimer/` |
| Ajouter un commentaire | `/articles/<slug>/` (formulaire en bas de l'article, POST) |
| Supprimer un commentaire | `/commentaires/<id>/supprimer/` (POST uniquement, via le bouton du commentaire) |
| Page publique d'un auteur | `/auteurs/<nom d'utilisateur>/` |
| Abonnés / abonnements d'un auteur | `/auteurs/<nom d'utilisateur>/abonnes/`, `/auteurs/<nom d'utilisateur>/abonnements/` |
| Suivre / ne plus suivre un auteur | `/auteurs/<nom d'utilisateur>/suivre/` (POST uniquement, via le bouton du profil ; réponse JSON pour le JavaScript) |
| Fil « Mes abonnements » | `/fil/` |
| Modifier mon profil (prénom, nom, biographie, avatar) | `/comptes/profil/modifier/` |
| Aimer / ne plus aimer un article | `/articles/<slug>/aimer/` (POST uniquement, via le bouton cœur ; réponse JSON pour le JavaScript) |
| Inscription | `/comptes/inscription/` |
| Connexion | `/comptes/connexion/` |
| Déconnexion | `/comptes/deconnexion/` (POST uniquement, via le bouton de la barre de navigation) |
| Administration | `/admin/` |

### Créer le superutilisateur (administrateur)

Le superutilisateur a accès à l'interface d'administration (`/admin/`) et peut aussi utiliser le site comme n'importe quel compte. Il se crée **une seule fois**, après `migrate`.

**1. Lancer la commande** (dans le dossier du projet, environnement virtuel activé) :

```powershell
cd django-blog-platform           # ou le dossier où le projet a été cloné
.\venv\Scripts\Activate.ps1       # l'invite commence par (venv)
python manage.py migrate          # crée les tables si ce n'est pas déjà fait
python manage.py createsuperuser
```

Dans l'**invite de commandes** (`cmd.exe`, invite sans `PS` devant), `Activate.ps1` ne fonctionne pas : utiliser le script `activate.bat`.

```bat
cd /d "D:\chemin\vers\django-blog-platform"
venv\Scripts\activate.bat
python manage.py migrate
python manage.py createsuperuser
```

Sans activer l'environnement, on peut aussi appeler directement son Python : `venv\Scripts\python.exe manage.py createsuperuser` (même chose pour `migrate` et `runserver`).

**2. Répondre aux questions** (les questions apparaissent une par une) :

| La console affiche | Que répondre |
|---|---|
| `Nom d’utilisateur (leave blank to use '…'):` | Un nom de connexion, par exemple `admin`. Lettres, chiffres et `@ . + - _` uniquement. Si on appuie directement sur Entrée, Django prend le nom proposé entre guillemets (le nom de la session Windows, en minuscules). |
| `Adresse électronique:` | Une adresse valide, par exemple `admin@exemple.com`. Elle peut rester vide, mais il vaut mieux en mettre une qui n'est utilisée par aucun autre compte du site. |
| `Password:` | Le mot de passe. **Rien ne s'affiche pendant la frappe** (ni lettres ni étoiles) : c'est normal. Valider avec Entrée. |
| `Password (again):` | Le même mot de passe, pour confirmation. |

En cas de succès, la console affiche : `Superuser created successfully.`

**3. Règles de mot de passe** (les mêmes que pour l'inscription sur le site) :

- au moins **8 caractères** ;
- pas un mot de passe **courant** (`password`, `12345678`, `azerty123`…) ;
- pas **uniquement des chiffres** ;
- pas trop **semblable** au nom d'utilisateur, au prénom, au nom ou à l'e-mail.

Exemple de mot de passe accepté : une phrase courte mêlant lettres, chiffres et symboles, que vous seul connaissez.

**4. Messages d'erreur possibles et que faire** :

| Message | Cause | Que faire |
|---|---|---|
| `ModuleNotFoundError: No module named 'dotenv'` (ou `'django'`) | L'environnement virtuel n'est pas activé : c'est le Python du système qui est utilisé (les chemins de l'erreur ne contiennent pas `venv`). | Activer l'environnement (`.\venv\Scripts\Activate.ps1` dans PowerShell, `venv\Scripts\activate.bat` dans `cmd.exe`), vérifier que l'invite commence par `(venv)`, puis relancer la commande. |
| `Error: That nom d’utilisateur is already taken.` | Ce nom de connexion existe déjà. | La question est reposée : choisir un autre nom. |
| `Error: Saisissez une adresse de courriel valide.` | L'adresse n'a pas un format valide. | La question est reposée : corriger l'adresse. |
| `Error: Your passwords didn't match.` | Les deux saisies du mot de passe sont différentes. | Les deux questions sont reposées : ressaisir le mot de passe deux fois à l'identique. |
| `Error: Blank passwords aren't allowed.` | Le mot de passe est vide. | Saisir un mot de passe. |
| `Ce mot de passe est trop court. Il doit contenir au minimum 8 caractères.` | Moins de 8 caractères. | Voir ci-dessous. |
| `Ce mot de passe est trop courant.` | Le mot de passe figure dans la liste des mots de passe les plus utilisés. | Voir ci-dessous. |
| `Ce mot de passe est entièrement numérique.` | Le mot de passe ne contient que des chiffres. | Voir ci-dessous. |
| `Le mot de passe est trop semblable au champ « nom d’utilisateur ».` | Le mot de passe ressemble trop au nom (ou à l'e-mail…). | Voir ci-dessous. |

Après un message sur la robustesse du mot de passe, Django demande :
`Bypass password validation and create user anyway? [y/N]:`
Répondre **`N`** (ou appuyer sur Entrée) : les questions du mot de passe sont reposées et on en choisit un meilleur. Répondre `y` créerait quand même le compte avec un mot de passe faible, ce qui est déconseillé.

Pour interrompre la commande à tout moment : **Ctrl+C** (message `Operation cancelled.`), puis la relancer.

**5. Vérifier que tout fonctionne** :

```powershell
python manage.py runserver
```

1. Ouvrir <http://127.0.0.1:8000/admin/> et se connecter avec le nom et le mot de passe choisis : la page « Administration de Django » s'affiche, avec les sections **Authentification et autorisation**, **Blog** et **Comptes**.
2. Ouvrir **Comptes › Profils** : le profil du superutilisateur existe déjà. Il a été créé automatiquement par le signal `post_save`, sans rien faire de plus.
3. Ouvrir <http://127.0.0.1:8000/> : le superutilisateur est aussi connecté sur le site. Son nom apparaît dans la barre de navigation ; un clic dessus ouvre sa page publique `/auteurs/<nom>/`.
4. En ligne de commande, on peut aussi vérifier sans ouvrir le navigateur :

```powershell
python manage.py shell -c "from django.contrib.auth.models import User; u = User.objects.filter(is_superuser=True).first(); print(u.username, u.is_superuser, hasattr(u, 'profile'))"
```

Résultat attendu : le nom choisi, puis `True True`.

En cas de mot de passe oublié : `python manage.py changepassword <nom>` permet d'en définir un nouveau, avec les mêmes questions `Password:` et `Password (again):`.

**6. Ce que l'administration permet de montrer** :

- **Blog › Articles** : liste avec statut, nombre de « j'aime » et de commentaires (colonnes triables), filtres par statut, date et auteur, recherche dans le titre et le contenu, navigation par date. Dans la fiche d'un article : slug en lecture seule et commentaires modifiables directement en bas de la page.
- **Blog › Commentaires** et **Blog › J'aime** : listes avec recherche et filtres. Ajouter deux fois le même « j'aime » est refusé (contrainte d'unicité).
- **Comptes › Abonnements** : abonner un utilisateur à lui-même est refusé (contrainte de la base).
- **Comptes › Profils** : biographie et présence d'un avatar pour chaque utilisateur.
- **Authentification et autorisation › Utilisateurs** : décocher **Actif** sur un compte, puis ouvrir sa page publique `/auteurs/<nom>/` : elle renvoie une erreur 404.

---

## Variables d'environnement

Elles sont lues depuis le fichier `.env` à la racine du projet (ignoré par Git). Le fichier [`.env.example`](.env.example) sert de modèle.

| Variable | Obligatoire | Valeur par défaut | Rôle |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | Oui | — | Clé secrète de Django (signatures, sessions, jetons CSRF). Le projet refuse de démarrer si elle est absente. |
| `DJANGO_DEBUG` | Non | `False` | Mode débogage. Mettre `True` en développement (pages d'erreur détaillées, fichiers statiques et médias servis par Django). |
| `DJANGO_ALLOWED_HOSTS` | Non | *(vide)* | Noms d'hôte autorisés, séparés par des virgules, par exemple `localhost,127.0.0.1`. |

---

## Structure du projet

```
django-blog-platform/
├── accounts/                # Comptes : profils, abonnements, authentification
│   ├── migrations/
│   ├── admin.py             # Administration de Profile et Follow
│   ├── apps.py              # Branchement des signaux
│   ├── author_urls.py       # /auteurs/<nom>/ : profil, abonnés, abonnements, suivre
│   ├── forms.py             # Formulaires d'inscription et de profil
│   ├── models.py            # Profile, Follow
│   ├── signals.py           # Création du profil, nettoyage des avatars
│   ├── tests.py
│   ├── urls.py              # inscription/, connexion/, deconnexion/, profil/modifier/
│   └── views.py             # Authentification, profils, abonnements (vue JSON toggle_follow)
├── blog/                    # Articles, commentaires, « j'aime »
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py              # Branchement des signaux
│   ├── forms.py             # Formulaires d'article et de commentaire
│   ├── models.py            # Article, Comment, Like (+ requêtes réutilisables)
│   ├── signals.py           # Nettoyage des images de couverture
│   ├── tests.py
│   ├── urls.py              # Articles, commentaires et « j'aime »
│   └── views.py             # Articles, fil « Mes abonnements », vue JSON toggle_like
├── config/                  # Configuration du projet
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── docs/                    # Documentation détaillée par phase et guide de démonstration
│   └── pdf/                 # Versions PDF (générées par scripts/build_docs_pdf.py)
├── scripts/
│   └── build_docs_pdf.py    # Génération des PDF de la documentation
├── static/
│   ├── css/style.css        # Ajustements visuels
│   └── js/                  # likes.js et follow.js (fetch, sans rechargement)
├── templates/
│   ├── base.html            # Barre de navigation, messages, pied de page
│   ├── accounts/            # Connexion, inscription, page d'auteur, profil, abonnés et abonnements
│   ├── blog/                # Liste, carte d'article, détail, formulaire, confirmation, « Mes articles », fil
│   └── includes/            # pagination.html, avatar.html (éléments réutilisables)
├── .env.example             # Modèle du fichier .env
├── .gitignore
├── manage.py
├── README.md
├── requirements.txt         # Dépendances du site
└── requirements-dev.txt     # Outils de développement (génération des PDF)
```

Les dossiers `media/` (fichiers envoyés par les utilisateurs), `venv/`, la base `db.sqlite3` et le fichier `.env` sont créés localement et ne sont pas versionnés.

---

## Modèle de données

Le projet s'appuie sur le modèle `User` intégré de Django.

```mermaid
erDiagram
    USER ||--|| PROFILE : "possède"
    USER ||--o{ ARTICLE : "écrit"
    USER ||--o{ COMMENT : "rédige"
    USER ||--o{ LIKE : "donne"
    USER ||--o{ FOLLOW : "suit (follower)"
    USER ||--o{ FOLLOW : "est suivi (following)"
    ARTICLE ||--o{ COMMENT : "reçoit"
    ARTICLE ||--o{ LIKE : "reçoit"

    USER {
        int id PK
        string username UK
        string email
        string first_name
        string last_name
    }
    PROFILE {
        int id PK
        int user_id FK, UK
        text bio "facultatif"
        image avatar "facultatif, avatars/"
        datetime created_at
    }
    FOLLOW {
        int id PK
        int follower_id FK
        int following_id FK
        datetime created_at
    }
    ARTICLE {
        int id PK
        int author_id FK
        string title "200 caractères max"
        string slug UK "généré depuis le titre"
        text content
        image cover_image "facultatif, covers/"
        string status "draft (défaut) ou published"
        datetime created_at
        datetime updated_at
    }
    COMMENT {
        int id PK
        int article_id FK
        int author_id FK
        text content
        datetime created_at
    }
    LIKE {
        int id PK
        int user_id FK
        int article_id FK
        datetime created_at
    }
```

**Contraintes en base de données**

| Modèle | Contrainte | Effet |
|---|---|---|
| `Follow` | `unique_follow` (`follower`, `following`) | On ne suit qu'une fois le même auteur. |
| `Follow` | `prevent_self_follow` (`follower ≠ following`) | On ne peut pas se suivre soi-même. |
| `Like` | `unique_like` (`user`, `article`) | Un utilisateur n'aime qu'une fois un article. |
| `Article` | `slug` unique | Chaque article a une adresse distincte. |

La suppression d'un utilisateur ou d'un article supprime en cascade les objets qui en dépendent (profil, articles, commentaires, « j'aime », abonnements).

---

## Règles métier

- Un visiteur non connecté peut lire les articles publiés, les commentaires et les profils.
- Seul un utilisateur connecté peut écrire, commenter, aimer et suivre.
- Seul l'auteur peut modifier ou supprimer son article (sinon erreur 403), après une page de confirmation pour la suppression.
- Un commentaire peut être supprimé par son auteur ou par l'auteur de l'article.
- Les brouillons ne sont visibles que par leur auteur ; pour tout autre utilisateur, la page renvoie une erreur 404.
- « J'aime » et « suivre » fonctionnent en bascule : un second clic annule l'action.
- On ne peut aimer qu'un article publié (y compris le sien) ; un brouillon ne peut pas être aimé, même par son auteur.
- On ne peut pas se suivre soi-même.
- Toute action qui modifie des données passe par une requête POST protégée par un jeton CSRF.

Déjà appliquées : la lecture libre des articles publiés et des commentaires, les permissions sur les articles (403 pour un autre utilisateur), la visibilité des brouillons (404), la page de confirmation avant suppression, la suppression des commentaires par leur auteur ou par l'auteur de l'article, les actions en POST avec jeton CSRF et les contraintes de données (unicité des « j'aime » et des abonnements, interdiction de se suivre soi-même). Le « j'aime » fonctionne en bascule (un second clic l'annule) et n'est possible que sur un article publié : on peut aimer ses propres articles publiés, mais aucun brouillon. Le bouton « Suivre » fonctionne aussi en bascule ; se suivre soi-même est refusé par la vue et par la contrainte de la base.

---

## Tests

Chaque application possède son fichier de tests (`accounts/tests.py`, `blog/tests.py`), écrit avec `django.test.TestCase`. Ils couvrent notamment la création automatique du profil, la génération et l'unicité des slugs, les contraintes des modèles, l'administration, l'inscription, la connexion et la déconnexion, ainsi que les pages d'articles : visibilité des brouillons, permissions de l'auteur, pagination, envoi d'image, nettoyage des images (y compris l'annulation d'une transaction), absence de requêtes N+1 sur la page d'accueil et sur la page d'un article, l'ajout et la suppression des commentaires selon les règles métier, la vue « j'aime » (bascule, réponses JSON, fonctionnement sans JavaScript, jeton CSRF obligatoire), les profils (page publique, statistiques, modification réservée au propriétaire, limite de taille des avatars, nettoyage des fichiers), ainsi que les abonnements (bascule, refus de se suivre soi-même, listes, fil « Mes abonnements », nombre de requêtes constant).

```bash
# Vérification de la configuration
python manage.py check

# Tous les tests
python manage.py test

# Les tests d'une seule application, avec le détail
python manage.py test accounts -v 2
```

---

## Documentation

Une documentation détaillée, rédigée phase par phase, se trouve dans le dossier [`docs/`](docs/README.md) : explication du code, notions Django, commandes, scénarios de test et questions possibles à l'oral. Un [guide de démonstration](docs/guide-demo.md) décrit un parcours complet de l'application.

**Version PDF** : dans [`docs/pdf/`](docs/pdf/), un PDF par phase, le guide de démonstration, et surtout la [documentation complète](docs/pdf/documentation-complete.pdf) (page de garde, table des matières cliquable, toutes les phases et le guide).

Pour régénérer les PDF après une modification des fichiers `.md` :

```powershell
pip install -r requirements-dev.txt     # une seule fois : outils de génération
python scripts/build_docs_pdf.py        # régénère tous les PDF dans docs/pdf/
```

Le script lit les fichiers `.md` de `docs/`, colore le code (Pygments), dessine le diagramme Mermaid et imprime les PDF avec un navigateur Chromium : **Microsoft Edge**, déjà présent sous Windows, convient. Sur une machine sans Edge ni Chrome : `python -m playwright install chromium`. Une connexion Internet est nécessaire pendant la génération, car la bibliothèque Mermaid est chargée depuis un CDN. Les dépendances de génération sont dans `requirements-dev.txt`, séparées de celles du site.

---

## Captures d'écran

Les captures seront ajoutées lors de la phase 9, dans le dossier `docs/screenshots/`.

| Page | Capture |
|---|---|
| Accueil et liste des articles | *à venir* |
| Détail d'un article (commentaires, « j'aime ») | *à venir* |
| Rédaction d'un article | *à venir* |
| Profil d'un auteur | *à venir* |
| Fil « Mes abonnements » | *à venir* |

---

## Auteurs

Projet réalisé en binôme dans le cadre du cours de **Programmation web** à **ESPRIT**.

**Ahmed Ben Arfa**

- GitHub : [github.com/AhmedBenArfa](https://github.com/AhmedBenArfa)
- LinkedIn : [linkedin.com/in/ahmedbenarfa](https://www.linkedin.com/in/ahmedbenarfa)

**Hager Khlas**
