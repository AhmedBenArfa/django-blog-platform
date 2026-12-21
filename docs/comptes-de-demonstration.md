# Comptes de démonstration

[← Sommaire de la documentation](README.md)

> **Comptes fictifs, uniquement pour la démonstration en local.** Ils sont créés par la commande `seed_demo` sur votre propre machine. Ces personnes, ces adresses e-mail (domaine `demo.blog.local`, qui n'existe pas) et ce mot de passe commun ne doivent jamais être utilisés sur un site en ligne.

**Superutilisateur : AhmedEtHager (mot de passe personnel, non communiqué).** Il n'est pas créé par `seed_demo` et n'est pas concerné par `--reset`.

## Créer ou réinitialiser les comptes (invite de commandes cmd.exe)

```bat
cd /d "D:\chemin\vers\django-blog-platform"
venv\Scripts\activate.bat
python manage.py seed_demo
python manage.py runserver
```

- `python manage.py seed_demo` crée les comptes et leurs contenus. Si les comptes existent déjà, la commande ne fait rien et l'indique.
- `python manage.py seed_demo --reset` supprime puis recrée **uniquement** les comptes de démonstration (e-mail en `@demo.blog.local`) et leurs contenus : vos autres comptes, dont le superutilisateur, ne sont pas touchés.

Message attendu : `Données de démonstration créées : 5 auteurs, 12 articles (2 brouillons), 14 commentaires, 17 « j'aime », 10 abonnements.`

## Adresses

| Page | Adresse |
|---|---|
| Connexion au site | <http://127.0.0.1:8000/comptes/connexion/> |
| Administration (superutilisateur uniquement) | <http://127.0.0.1:8000/admin/> |

Les comptes de démonstration ne sont pas administrateurs : ils se connectent au site, pas à l'administration.

## Les comptes

Mot de passe commun : **`demo-blog-2026`** (sauf si la commande a été lancée avec `--password`).

| Nom d'utilisateur | Nom | E-mail | Mot de passe | Profil |
|---|---|---|---|---|
| `sarra` | Sarra Ben Salem | `sarra@demo.blog.local` | `demo-blog-2026` | Biographie, avatar violet |
| `youssef` | Youssef Trabelsi | `youssef@demo.blog.local` | `demo-blog-2026` | Biographie, avatar vert |
| `ines` | Inès Gharbi | `ines@demo.blog.local` | `demo-blog-2026` | Biographie, avatar rose |
| `karim` | Karim Mansour | `karim@demo.blog.local` | `demo-blog-2026` | Biographie, sans avatar (initiale) |
| `lina` | Lina Haddad | `lina@demo.blog.local` | `demo-blog-2026` | Sans biographie ni avatar |

## Ce que contient chaque compte

| Compte | Articles publiés | Brouillons | Abonnements (suit) | Abonnés | Commentaires écrits | « J'aime » donnés |
|---|---|---|---|---|---|---|
| `sarra` | 3 | 0 | 3 | 4 | 4 | 4 |
| `youssef` | 2 | 1 | 2 | 2 | 4 | 4 |
| `ines` | 2 | 1 | 1 | 2 | 2 | 3 |
| `karim` | 2 | 0 | 2 | 2 | 2 | 3 |
| `lina` | 1 | 0 | 2 | 0 | 2 | 3 |

Détail des articles et des abonnements :

| Compte | Articles publiés | Brouillon | Suit |
|---|---|---|---|
| `sarra` | Bien démarrer avec Django 5.2 ; Les vues basées sur des classes, sans douleur ; Optimiser ses requêtes avec select_related | — | youssef, ines, karim |
| `youssef` | Fetch et CSRF : envoyer un formulaire sans recharger la page ; Accessibilité : trois réflexes pour vos boutons | Notes sur les tests de bout en bout | sarra, karim |
| `ines` | Un été à Sidi Bou Saïd ; Balade dans la médina de Tunis | Djerba en cinq étapes | sarra |
| `karim` | Sauvegarder une base SQLite proprement ; Les secrets n'ont rien à faire dans Git | — | sarra, youssef |
| `lina` | Mon premier article | — | sarra, ines |

## À essayer avec chaque compte

### sarra

1. Ouvrir sa page publique <http://127.0.0.1:8000/auteurs/sarra/> : 3 articles publiés, 4 abonnés, 3 abonnements, avatar violet.
2. **Mes abonnements** : les articles publiés de youssef, ines et karim.
3. Ouvrir son article « Bien démarrer avec Django 5.2 » : en tant qu'autrice, elle voit une corbeille sur **tous** les commentaires (y compris ceux de youssef et lina) et peut les supprimer.

### youssef

1. **Mes articles** : son brouillon « Notes sur les tests de bout en bout » (badge « Brouillon »), absent de l'accueil.
2. Ouvrir « Un été à Sidi Bou Saïd » : le cœur est déjà rouge (il aime cet article). Cliquer dessus retire le « j'aime » sans recharger la page. Une corbeille n'apparaît que sur son propre commentaire.
3. Ouvrir <http://127.0.0.1:8000/articles/bien-demarrer-avec-django-52/modifier/> (article de sarra) : page **403** « Accès refusé ».

### ines

1. **Mes articles** : son brouillon « Djerba en cinq étapes ». En l'ouvrant, un bandeau indique qu'il n'est visible que par elle, et il n'a pas de bouton « j'aime ».
2. Se déconnecter (ou utiliser un autre compte) et ouvrir <http://127.0.0.1:8000/articles/djerba-en-cinq-etapes/> : erreur **404**, le brouillon reste invisible.
3. Ouvrir « Un été à Sidi Bou Saïd » : 3 commentaires, dont sa réponse marquée du badge « Auteur ».

### karim

1. Ouvrir <http://127.0.0.1:8000/auteurs/karim/> : pas d'avatar, son initiale « K » s'affiche à la place.
2. Modifier son article « Sauvegarder une base SQLite proprement » et lui ajouter une image de couverture.
3. Cliquer sur la statistique **abonnés** de sa page : la liste affiche sarra et youssef.

### lina

1. Ouvrir sa page <http://127.0.0.1:8000/auteurs/lina/> : « Aucune biographie pour le moment », 0 abonné. Puis **Modifier mon profil** : ajouter une biographie et un avatar (le prénom « Lina » est déjà rempli).
2. Ouvrir la page de karim et cliquer sur **Suivre** : le bouton devient « Abonné » et le compteur passe à 3 abonnés, sans rechargement. **Mes abonnements** affiche alors aussi les articles de karim.
3. Taper `ete` dans le champ de recherche : « Un été à Sidi Bou Saïd » est trouvé, malgré l'accent.

Pour revenir à l'état de départ après ces essais : `python manage.py seed_demo --reset`.
