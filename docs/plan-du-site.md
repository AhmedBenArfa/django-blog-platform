# Plan du site : toutes les adresses

[← Sommaire de la documentation](README.md)

Toutes les adresses de l'application, avec un exemple cliquable quand le serveur tourne (`python manage.py runserver`). Les exemples utilisent les données créées par `python manage.py seed_demo` : les comptes de démonstration sont décrits dans la fiche [Comptes de démonstration](comptes-de-demonstration.md).

## Pages publiques (tout le monde, même sans compte)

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

## Pages réservées aux utilisateurs connectés

Sans être connecté, ces adresses renvoient vers la page de connexion, puis ramènent sur la page demandée.

| Page | Adresse (exemple cliquable) | Qui peut l'ouvrir |
|---|---|---|
| Écrire un article | <http://127.0.0.1:8000/ecrire/> | Utilisateur connecté |
| Mes articles (brouillons compris) | <http://127.0.0.1:8000/mes-articles/> | Utilisateur connecté |
| Fil « Mes abonnements » | <http://127.0.0.1:8000/fil/> | Utilisateur connecté |
| Modifier mon profil (prénom, nom, biographie, avatar) | <http://127.0.0.1:8000/comptes/profil/modifier/> | Utilisateur connecté (toujours son propre profil) |

## Pages réservées à l'auteur d'un article

| Page | Adresse (exemple cliquable) | Qui peut l'ouvrir |
|---|---|---|
| Brouillon (visible uniquement par son auteur) | <http://127.0.0.1:8000/articles/djerba-en-cinq-etapes/> | ines (autrice) ; 404 pour tous les autres |
| Modifier un article | <http://127.0.0.1:8000/articles/un-ete-a-sidi-bou-said/modifier/> | ines (autrice) ; 403 pour un autre utilisateur |
| Supprimer un article (page de confirmation) | <http://127.0.0.1:8000/articles/un-ete-a-sidi-bou-said/supprimer/> | ines (autrice) ; 403 pour un autre utilisateur |

## Actions déclenchées par des boutons (POST uniquement)

Ces adresses ne s'ouvrent pas dans la barre d'adresse : elles modifient des données, donc elles n'acceptent que des requêtes POST avec jeton CSRF, envoyées par les boutons du site. Ouvertes directement (GET), elles répondent **405** (méthode non autorisée).

| Action | Adresse | Bouton concerné |
|---|---|---|
| Ajouter un commentaire | `/articles/<slug>/` | « Publier le commentaire », en bas d'un article |
| Aimer / ne plus aimer un article | `/articles/<slug>/aimer/` | Cœur, sur la page d'un article publié |
| Supprimer un commentaire | `/commentaires/<numéro>/supprimer/` | Corbeille d'un commentaire (auteur du commentaire ou de l'article) |
| Suivre / ne plus suivre un auteur | `/auteurs/<nom>/suivre/` | « Suivre » / « Abonné », sur la page d'un auteur |
| Supprimer un article | `/articles/<slug>/supprimer/` | « Oui, supprimer », sur la page de confirmation |
| Déconnexion | `/comptes/deconnexion/` | « Déconnexion », dans la barre de navigation |

## Administration (superutilisateur uniquement)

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

## Fichiers et pages techniques

| Page | Adresse (exemple cliquable) | Remarque |
|---|---|---|
| Icône du site | <http://127.0.0.1:8000/favicon.ico> | Redirige vers `/static/favicon.ico` |
| Feuille de style du site | <http://127.0.0.1:8000/static/css/style.css> | Fichiers statiques (CSS, JavaScript, icônes) |
| Image envoyée (couverture, avatar) | <http://127.0.0.1:8000/media/covers/demo-7.png> | Fichiers envoyés, servis par Django en développement (`DEBUG=True`) |
| Page inexistante | <http://127.0.0.1:8000/page-inexistante/> | Erreur 404 (page personnalisée avec `DEBUG=False`) |
