# Plateforme de blog multi-utilisateurs

Application web Django où chaque utilisateur peut publier des articles, commenter, aimer les articles des autres, gérer son profil et suivre ses auteurs préférés pour retrouver leurs publications dans un fil personnalisé.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)

> Projet réalisé en binôme par **Ahmed Ben Arfa** et **Hager Khlas** dans le cadre du cours de **Programmation web** à **ESPRIT**, développé en neuf phases, toutes réalisées (voir la feuille de route).

![Page d'accueil](docs/screenshots/accueil.png)

---

## Sommaire

- [Démarrage rapide (après téléchargement depuis GitHub)](#démarrage-rapide-après-téléchargement-depuis-github)
- [Fonctionnalités](#fonctionnalités)
- [Feuille de route](#feuille-de-route)
- [Stack technique](#stack-technique)
- [Installation](#installation)
  - [Créer le superutilisateur](#créer-le-superutilisateur-administrateur)
- [Plan du site (toutes les adresses)](#plan-du-site-toutes-les-adresses)
- [Variables d'environnement](#variables-denvironnement)
- [Structure du projet](#structure-du-projet)
- [Modèle de données](#modèle-de-données)
- [Règles métier](#règles-métier)
- [Tests](#tests)
- [Documentation](#documentation)
- [Captures d'écran](#captures-décran)
- [Auteurs](#auteurs)

---

## Démarrage rapide (après téléchargement depuis GitHub)

Également disponible en document séparé : [`docs/demarrage-rapide.md`](docs/demarrage-rapide.md) et [PDF](docs/pdf/demarrage-rapide.pdf) ; l'installation détaillée est dans la section [Installation](#installation).

Cette page permet de lancer le projet après l'avoir téléchargé depuis GitHub, avec un site **déjà rempli de données fictives** (auteurs, articles, commentaires, « j'aime », abonnements). Il faut environ cinq minutes.

**Prérequis** : Python 3.10 ou plus récent (le projet est développé et testé avec Python 3.13). Pour cloner le dépôt avec Git, il faut aussi Git ; le téléchargement en ZIP ne le demande pas.

> La base de données et les images ne sont **pas** dans le dépôt GitHub (`db.sqlite3` et `media/` sont ignorés par Git). Après le téléchargement, la base est donc vide : c'est la commande `seed_demo` (étape 5) qui crée les données fictives.

### Les étapes (Windows, invite de commandes cmd.exe)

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

### Ce qu'affichent les commandes

| Étape | Message attendu |
|---|---|
| 3. `pip install -r requirements.txt` | `Successfully installed …` (ou rien si tout est déjà installé) |
| 5. `python manage.py migrate` | Une liste de lignes `Applying … OK` |
| 5. `python manage.py seed_demo` | `Données de démonstration créées : 5 auteurs, 12 articles (2 brouillons), 14 commentaires, 17 « j'aime », 10 abonnements.` |
| 6. `python manage.py createsuperuser` | Questions sur le nom, l'e-mail et le mot de passe, puis `Superuser created successfully.` |
| 7. `python manage.py runserver` | `Starting development server at http://127.0.0.1:8000/` |

### Se connecter avec un compte fictif

| Compte | Mot de passe | Ce qu'il permet de voir |
|---|---|---|
| `youssef` | `demo-blog-2026` | Un brouillon dans « Mes articles », des « j'aime » déjà donnés, son fil « Mes abonnements » |
| `sarra` | `demo-blog-2026` | L'autrice la plus suivie (4 abonnés), qui peut supprimer les commentaires de ses articles |
| `ines`, `karim`, `lina` | `demo-blog-2026` | Voir la fiche [Comptes de démonstration](docs/comptes-de-demonstration.md) |

Connexion : <http://127.0.0.1:8000/comptes/connexion/>. Ces comptes sont **fictifs**, réservés à la démonstration en local. Ils ne donnent pas accès à l'administration : pour <http://127.0.0.1:8000/admin/>, utiliser le compte créé à l'étape 6.

### Autres systèmes

| Étape | PowerShell (Windows) | Linux / macOS |
|---|---|---|
| 2. Activer l'environnement | `.\venv\Scripts\Activate.ps1` | `source venv/bin/activate` (créé avec `python3 -m venv venv`) |
| 4. Créer `.env` | `Copy-Item .env.example .env` | `cp .env.example .env` |

Toutes les autres commandes sont identiques. Si PowerShell refuse l'activation : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### En cas de problème

| Symptôme | Cause et solution |
|---|---|
| `ModuleNotFoundError: No module named 'dotenv'` (ou `'django'`) | L'environnement virtuel n'est pas activé : refaire l'étape 2. L'invite doit commencer par `(venv)`. |
| `'python' n'est pas reconnu…` | Python n'est pas installé, ou pas dans le PATH. Sous Windows, essayer `py -m venv venv` à l'étape 2. |
| `La variable DJANGO_SECRET_KEY est absente` | Le fichier `.env` n'existe pas : refaire l'étape 4 dans le dossier du projet. |
| `Les données de démonstration existent déjà.` | `seed_demo` a déjà été lancée : rien à faire. Pour repartir de zéro : `python manage.py seed_demo --reset`. |
| La page d'accueil indique « Aucun article publié » | `seed_demo` n'a pas été lancée : l'arrêter (Ctrl+C), lancer `python manage.py seed_demo`, puis relancer `runserver`. |

### Remettre les données fictives à zéro

```bat
python manage.py seed_demo --reset
```

Cette commande supprime puis recrée uniquement les comptes fictifs (e-mail en `@demo.blog.local`) et leurs contenus. Les autres comptes, dont l'administrateur créé à l'étape 6, ne sont pas touchés.

---

## Fonctionnalités

### Ce que permet l'application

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
- **Recherche d'articles** dans le titre et le contenu des articles publiés, sans tenir compte des majuscules ni des accents (« ete » trouve « Été »), avec une pagination qui conserve la recherche.
- **Finitions** : pages d'erreur 404, 403 et 500 personnalisées, favicon, lien actif dans la barre de navigation, pagination sur toutes les listes.
- **Données de démonstration** : la commande `python manage.py seed_demo` crée des auteurs, articles, commentaires, « j'aime » et abonnements réalistes.
- **Nettoyage des images** : le fichier d'une image de couverture ou d'un avatar est supprimé du disque quand il est remplacé ou retiré, ou quand l'article ou l'utilisateur est supprimé, uniquement après validation de la transaction.
- **Modèles de données complets** : profils, abonnements, articles, commentaires et « j'aime », avec contraintes en base de données.
- **Slug d'article automatique** à partir du titre (accents supprimés, suffixe `-2`, `-3`… en cas de doublon).
- **Interface d'administration** pour tous les modèles : listes, recherche, filtres, compteurs de « j'aime » et de commentaires.
- **Interface en français** (Bootstrap 5.3, Bootstrap Icons), messages de confirmation affichés en alertes.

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
- [x] **Phase 9 — Finitions** : recherche, pagination, pages 404/403, favicon, commande `seed_demo`, captures d'écran, tests finaux.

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

# 7. (Facultatif) Générer des données de démonstration
python manage.py seed_demo

# 8. Vérifier que tout fonctionne (facultatif)
python manage.py test

# 9. Lancer le serveur de développement
python manage.py runserver
```

### Windows (invite de commandes cmd.exe)

Seules trois commandes diffèrent de PowerShell. Les autres sont identiques, à partir de l'étape 3.

```bat
:: 2. Activer l'environnement virtuel (Activate.ps1 ne fonctionne pas dans cmd.exe)
python -m venv venv
venv\Scripts\activate.bat

:: 4. Créer le fichier .env à partir du modèle
copy .env.example .env
```

L'invite doit commencer par `(venv)` une fois l'environnement activé. Sinon, la commande `python manage.py …` utilise le Python du système, et l'erreur `No module named 'dotenv'` apparaît.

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

# 7. (Facultatif) Générer des données de démonstration
python manage.py seed_demo

# 8. Vérifier que tout fonctionne (facultatif)
python manage.py test

# 9. Lancer le serveur de développement
python manage.py runserver
```

Le site est ensuite accessible sur <http://127.0.0.1:8000/>.

### Données de démonstration

La commande `seed_demo` remplit la base avec 5 auteurs (`sarra`, `youssef`, `ines`, `karim`, `lina`), 12 articles (dont 2 brouillons) avec des images de couverture, 14 commentaires, 17 « j'aime » et 10 abonnements. Ces comptes de démonstration utilisent le mot de passe **`demo-blog-2026`** (modifiable avec `--password`), réservé à la démonstration locale.

| Commande | Effet |
|---|---|
| `python manage.py seed_demo` | Crée les données (ne fait rien si elles existent déjà). |
| `python manage.py seed_demo --reset` | Supprime puis recrée **uniquement** les comptes de démonstration (e-mail en `@demo.blog.local`) et leurs contenus. |
| `python manage.py seed_demo --no-images` | Sans images de couverture ni avatars. |

Par sécurité, la commande refuse de s'exécuter quand `DEBUG` est désactivé (sauf avec `--force`). La fiche [`docs/comptes-de-demonstration.md`](docs/comptes-de-demonstration.md) (et sa version [PDF](docs/pdf/comptes-de-demonstration.pdf)) détaille chaque compte et ce qu'on peut y essayer.

La liste complète des pages, avec un exemple cliquable pour chacune et qui peut l'ouvrir, se trouve dans la section [Plan du site](#plan-du-site-toutes-les-adresses).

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

## Plan du site (toutes les adresses)

Également disponible en document séparé : [`docs/plan-du-site.md`](docs/plan-du-site.md) et [PDF](docs/pdf/plan-du-site.pdf).

Toutes les adresses de l'application, avec un exemple cliquable quand le serveur tourne (`python manage.py runserver`). Les exemples utilisent les données créées par `python manage.py seed_demo` : les comptes de démonstration sont décrits dans la fiche [Comptes de démonstration](docs/comptes-de-demonstration.md).

### Pages publiques (tout le monde, même sans compte)

| Page | Adresse (exemple cliquable) | Qui peut l'ouvrir |
|---|---|---|
| Accueil : articles publiés, 6 par page | <http://127.0.0.1:8000/> | Tout le monde |
| Accueil, page 2 | <http://127.0.0.1:8000/?page=2> | Tout le monde |
| Recherche (titre et contenu, sans accents) | <http://127.0.0.1:8000/recherche/?q=tunis> | Tout le monde |
| Page d'un article, avec ses commentaires | <http://127.0.0.1:8000/articles/un-ete-a-sidi-bou-said/> | Tout le monde (articles publiés) |
| Page publique d'un auteur | <http://127.0.0.1:8000/auteurs/sarra/> | Tout le monde |
| Abonnés d'un auteur | <http://127.0.0.1:8000/auteurs/sarra/abonnes/> | Tout le monde |
| Abonnements d'un auteur | <http://127.0.0.1:8000/auteurs/sarra/abonnements/> | Tout le monde |
| Inscription | <http://127.0.0.1:8000/comptes/inscription/> | Tout le monde (un utilisateur connecté est renvoyé à l'accueil) |
| Connexion | <http://127.0.0.1:8000/comptes/connexion/> | Tout le monde (un utilisateur connecté est renvoyé à l'accueil) |

### Pages réservées aux utilisateurs connectés

Sans être connecté, ces adresses renvoient vers la page de connexion, puis ramènent sur la page demandée.

| Page | Adresse (exemple cliquable) | Qui peut l'ouvrir |
|---|---|---|
| Écrire un article | <http://127.0.0.1:8000/ecrire/> | Utilisateur connecté |
| Mes articles (brouillons compris) | <http://127.0.0.1:8000/mes-articles/> | Utilisateur connecté |
| Fil « Mes abonnements » | <http://127.0.0.1:8000/fil/> | Utilisateur connecté |
| Modifier mon profil (prénom, nom, biographie, avatar) | <http://127.0.0.1:8000/comptes/profil/modifier/> | Utilisateur connecté (toujours son propre profil) |

### Pages réservées à l'auteur d'un article

| Page | Adresse (exemple cliquable) | Qui peut l'ouvrir |
|---|---|---|
| Brouillon (visible uniquement par son auteur) | <http://127.0.0.1:8000/articles/djerba-en-cinq-etapes/> | ines (autrice) ; 404 pour tous les autres |
| Modifier un article | <http://127.0.0.1:8000/articles/un-ete-a-sidi-bou-said/modifier/> | ines (autrice) ; 403 pour un autre utilisateur |
| Supprimer un article (page de confirmation) | <http://127.0.0.1:8000/articles/un-ete-a-sidi-bou-said/supprimer/> | ines (autrice) ; 403 pour un autre utilisateur |

### Actions déclenchées par des boutons (POST uniquement)

Ces adresses ne s'ouvrent pas dans la barre d'adresse : elles modifient des données, donc elles n'acceptent que des requêtes POST avec jeton CSRF, envoyées par les boutons du site. Ouvertes directement (GET), elles répondent **405** (méthode non autorisée).

| Action | Adresse | Bouton concerné |
|---|---|---|
| Ajouter un commentaire | `/articles/<slug>/` | « Publier le commentaire », en bas d'un article |
| Aimer / ne plus aimer un article | `/articles/<slug>/aimer/` | Cœur, sur la page d'un article publié |
| Supprimer un commentaire | `/commentaires/<numéro>/supprimer/` | Corbeille d'un commentaire (auteur du commentaire ou de l'article) |
| Suivre / ne plus suivre un auteur | `/auteurs/<nom>/suivre/` | « Suivre » / « Abonné », sur la page d'un auteur |
| Supprimer un article | `/articles/<slug>/supprimer/` | « Oui, supprimer », sur la page de confirmation |
| Déconnexion | `/comptes/deconnexion/` | « Déconnexion », dans la barre de navigation |

### Administration (superutilisateur uniquement)

Connexion avec le superutilisateur créé par `createsuperuser` (ici `AhmedEtHager`). Les comptes de démonstration n'y ont pas accès.

| Page | Adresse (exemple cliquable) |
|---|---|
| Accueil de l'administration | <http://127.0.0.1:8000/admin/> |
| Articles (compteurs, filtres, recherche, commentaires dans la fiche) | <http://127.0.0.1:8000/admin/blog/article/> |
| Commentaires | <http://127.0.0.1:8000/admin/blog/comment/> |
| « J'aime » | <http://127.0.0.1:8000/admin/blog/like/> |
| Abonnements | <http://127.0.0.1:8000/admin/accounts/follow/> |
| Profils | <http://127.0.0.1:8000/admin/accounts/profile/> |
| Utilisateurs (dont la case « Actif ») | <http://127.0.0.1:8000/admin/auth/user/> |
| Groupes | <http://127.0.0.1:8000/admin/auth/group/> |

### Fichiers et pages techniques

| Page | Adresse (exemple cliquable) | Remarque |
|---|---|---|
| Icône du site | <http://127.0.0.1:8000/favicon.ico> | Redirige vers `/static/favicon.ico` |
| Feuille de style du site | <http://127.0.0.1:8000/static/css/style.css> | Fichiers statiques (CSS, JavaScript, icônes) |
| Image envoyée (couverture, avatar) | <http://127.0.0.1:8000/media/covers/demo-7.png> | Fichiers envoyés, servis par Django en développement (`DEBUG=True`) |
| Page inexistante | <http://127.0.0.1:8000/page-inexistante/> | Erreur 404 (page personnalisée avec `DEBUG=False`) |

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
│   ├── management/commands/seed_demo.py  # Données de démonstration
│   ├── models.py            # Article, Comment, Like (+ requêtes réutilisables)
│   ├── search.py            # Recherche sans accents (fonction SQLite)
│   ├── signals.py           # Nettoyage des images de couverture
│   ├── tests.py
│   ├── urls.py              # Articles, commentaires et « j'aime »
│   └── views.py             # Articles, recherche, fil « Mes abonnements », vue JSON toggle_like
├── config/                  # Configuration du projet
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── docs/                    # Documentation détaillée par phase et guide de démonstration
│   ├── comptes-de-demonstration.md  # Comptes créés par seed_demo
│   ├── demarrage-rapide.md  # Lancer le site avec les données fictives
│   ├── plan-du-site.md      # Toutes les adresses du site
│   ├── pdf/                 # Versions PDF (générées par scripts/build_docs_pdf.py)
│   └── screenshots/         # Captures d'écran du README
├── scripts/
│   ├── build_docs_pdf.py    # Génération des PDF de la documentation
│   └── vendor/mermaid/      # Copie locale de Mermaid 11.17.2 (licence MIT)
├── static/
│   ├── favicon.svg, favicon.ico  # Icône du site
│   ├── css/style.css        # Ajustements visuels
│   └── js/                  # likes.js et follow.js (fetch, sans rechargement)
├── templates/
│   ├── base.html            # Barre de navigation (recherche, lien actif), messages, pied de page
│   ├── 403.html, 404.html, 500.html  # Pages d'erreur personnalisées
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

Chaque application possède son fichier de tests (`accounts/tests.py`, `blog/tests.py`), écrit avec `django.test.TestCase`. Ils couvrent notamment la création automatique du profil, la génération et l'unicité des slugs, les contraintes des modèles, l'administration, l'inscription, la connexion et la déconnexion, ainsi que les pages d'articles : visibilité des brouillons, permissions de l'auteur, pagination, envoi d'image, nettoyage des images (y compris l'annulation d'une transaction), absence de requêtes N+1 sur la page d'accueil et sur la page d'un article, l'ajout et la suppression des commentaires selon les règles métier, la vue « j'aime » (bascule, réponses JSON, fonctionnement sans JavaScript, jeton CSRF obligatoire), les profils (page publique, statistiques, modification réservée au propriétaire, limite de taille des avatars, nettoyage des fichiers), les abonnements (bascule, refus de se suivre soi-même, listes, fil « Mes abonnements », nombre de requêtes constant), ainsi que la recherche sans accents, les pages d'erreur, le favicon et la commande `seed_demo`. Le projet compte **217 tests**, qui passent tous.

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

**Version PDF** : dans [`docs/pdf/`](docs/pdf/), un PDF par phase, le guide de démonstration, la fiche des [comptes de démonstration](docs/pdf/comptes-de-demonstration.pdf), et surtout la [documentation complète](docs/pdf/documentation-complete.pdf) (page de garde, table des matières cliquable, démarrage rapide, toutes les phases, le guide et le plan du site).

Pour régénérer les PDF après une modification des fichiers `.md` :

```powershell
pip install -r requirements-dev.txt         # une seule fois : outils de génération
python scripts/build_docs_pdf.py            # régénère les PDF dont les sources ont changé
python scripts/build_docs_pdf.py --force    # régénère tous les PDF
```

- **Fonctionnement :** le script lit les fichiers `.md` de `docs/`, colore le code (Pygments) et dessine le diagramme du modèle de données (Mermaid). Il imprime ensuite les PDF avec un navigateur Chromium : **Microsoft Edge**, déjà présent sous Windows, convient. Sur une machine sans Edge ni Chrome : `python -m playwright install chromium`.
- **Hors ligne :** la bibliothèque Mermaid 11.17.2 est copiée dans [`scripts/vendor/mermaid/`](scripts/vendor/mermaid/), avec sa licence MIT, sa version et son empreinte. Aucune connexion Internet n'est nécessaire : le script bloque même toute requête réseau pendant l'impression.
- **Déterministe :**
  - la date (page de garde et métadonnées) est celle du **dernier commit qui a modifié les sources** du PDF, ou la date du jour si elles ont des modifications non commitées ;
  - un PDF n'est régénéré que si ses sources, le script, la bibliothèque ou cette date ont changé. Leurs empreintes sont enregistrées dans `docs/pdf/build-manifest.json`. Relancer le script sans rien modifier ne change donc aucun fichier.
- **Dépendances :** les outils de génération sont dans `requirements-dev.txt`, séparés de ceux du site.

---

## Captures d'écran

Captures réalisées avec les données de `seed_demo` (dossier [`docs/screenshots/`](docs/screenshots/)).

**Page d'un article** : « j'aime » en bascule, commentaires, badge « Auteur », suppression de son propre commentaire.

![Page d'un article](docs/screenshots/article.png)

**Page publique d'un auteur** : avatar, biographie, statistiques, bouton « Abonné », articles publiés.

![Profil d'un auteur](docs/screenshots/profil.png)

**Fil « Mes abonnements »** : les articles publiés des auteurs suivis.

![Fil « Mes abonnements »](docs/screenshots/fil-abonnements.png)

**Recherche** : insensible aux majuscules et aux accents.

![Recherche](docs/screenshots/recherche.png)

**Rédaction d'un article** : formulaire avec image de couverture et statut.

![Rédaction d'un article](docs/screenshots/ecrire.png)

**Administration** (superutilisateur) : accueil, liste des articles avec compteurs et filtres, fiche d'un article avec ses commentaires, abonnements.

![Administration : accueil](docs/screenshots/admin-accueil.png)

![Administration : articles](docs/screenshots/admin-articles.png)

![Administration : fiche d'un article et ses commentaires](docs/screenshots/admin-article-commentaires.png)

![Administration : abonnements](docs/screenshots/admin-abonnements.png)

**Sur mobile** : la barre de navigation se replie et la page s'adapte à la largeur de l'écran.

<img src="docs/screenshots/mobile-article.png" alt="Page d'un article sur mobile" width="320">

---

## Auteurs

Projet réalisé en binôme dans le cadre du cours de **Programmation web** à **ESPRIT**.

**Ahmed Ben Arfa**

- GitHub : [github.com/AhmedBenArfa](https://github.com/AhmedBenArfa)
- LinkedIn : [linkedin.com/in/ahmedbenarfa](https://www.linkedin.com/in/ahmedbenarfa)

**Hager Khlas**

- GitHub : [github.com/hagerkhlas-max](https://github.com/hagerkhlas-max)
- LinkedIn : [linkedin.com/in/hager-khlas-158b061b1](https://www.linkedin.com/in/hager-khlas-158b061b1)
